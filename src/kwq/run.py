"""CLI: uv run python -m kwq.run kwq_test/ai_robotics.yaml --version v1 [--rows N]"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from kwq.bands import PER_BAND
from kwq.compare import map2d, read_labels
from kwq.config import load_search
from kwq.enrich import get_concepts, get_metadata
from kwq.hyde import HydeError, add_hyde_scores
from kwq.judge import JudgeError, judge_version
from kwq.embed import cosine_summary, cosine_to_centroid, definition_scores, fetch_embeddings
from kwq.metrics import MIN_RELEVANCE, SEED, entropy_replicates, for_distribution, overlap, replicate_samples
from kwq.solr import count_kwq, run_kwq


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("yaml_path")
    ap.add_argument("--version", required=True)
    ap.add_argument("--rows", type=int, default=10_000_000, help="row cap, use small for smoke tests")
    ap.add_argument("--count-only", action="store_true", help="print numFound and exit, pulls no rows")
    ap.add_argument("--skip-embed", action="store_true", help="skip the embeddings / cosine step")
    ap.add_argument("--skip-judge", action="store_true", help="skip the LLM relevance judge (stratified precision)")
    ap.add_argument("--judge-per-band", type=int, default=PER_BAND, help="docs the judge scores in each of the 5 SOLR-score bands")
    ap.add_argument("--max-docs", type=int, help="override the YAML max_docs guard")
    ap.add_argument("--search-field", help="override the YAML search_field (for comparing fields)")
    a = ap.parse_args()

    search = load_search(a.yaml_path)
    v = search.get(a.version)
    field = a.search_field or v.search_field
    if a.count_only:
        n = count_kwq(v.kwq, field, v.first_year, v.last_year, v.pub_classes)
        print(f"{search.search_name}/{v.version} [{field}, {v.first_year}-{v.last_year or 'now'}, types: {v.pub_classes or 'all'}]: {n:,} publications")
        return
    max_docs = a.max_docs if a.max_docs is not None else v.max_docs
    n_hits = count_kwq(v.kwq, field, v.first_year, v.last_year, v.pub_classes)
    if n_hits > max_docs:
        raise SystemExit(f"{n_hits:,} hits exceeds max_docs={max_docs:,}; nothing pulled. "
                         f"Rerun with --max-docs {n_hits} to proceed, or narrow the query.")
    frames = [run_kwq(v.kwq, dt, field, v.first_year, v.last_year, v.pub_classes, rows=a.rows) for dt in v.doc_types]
    raw = pd.concat(frames, ignore_index=True).drop_duplicates(["id", "doc_type"])

    raw_dir = Path("data/raw") / search.search_name / v.version
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw.to_parquet(raw_dir / "solr_hits.parquet", index=False)
    (raw_dir / "query.json").write_text(json.dumps(
        {**v.model_dump(), "search_field": field, "run_at": datetime.now(timezone.utc).isoformat()}, indent=2))
    # Enrich (title, pub_year, FoR), then apply FoR filters. Year is filtered inside SOLR.
    ids = raw["id"].tolist()
    meta = get_metadata(ids)
    n_not_in_gbq = len(set(ids)) - len(meta)  # SOLR hits with no row in the BigQuery view (index/release lag); dropped
    if v.for_level1:
        meta = meta[meta["for_level1"].apply(lambda x: any(f in v.for_level1 for f in x))]
    if v.for_level2:
        meta = meta[meta["for_level2"].apply(lambda x: any(f in v.for_level2 for f in x))]
    meta = meta.merge(raw[["id", "score", "doc_type", "pub_class"]], on="id")
    kept = meta["id"].tolist()

    out_dir = Path("data/interim") / search.search_name / v.version
    out_dir.mkdir(parents=True, exist_ok=True)
    meta.to_parquet(out_dir / "docs.parquet", index=False)

    # FIXED-SEED sampling (see RANDOMNESS NOTE in metrics.py): N_REPLICATES disjoint samples of 5,000 docs.
    # reps[0] also feeds embeddings. The concepts query scans the same ~52 GB for 5k or 15k ids, so the
    # extra replicates are free.
    reps = replicate_samples(kept)
    sample = reps[0]
    concepts = get_concepts([i for r in reps for i in r])
    metrics = {
        "search_name": search.search_name, "version": v.version,
        "n_solr_hits": len(raw), "n_not_in_gbq": n_not_in_gbq, "n_docs": len(kept),
        "n_by_type": meta["doc_type"].value_counts().to_dict(),
        "n_by_pub_class": meta["pub_class"].fillna("unknown").value_counts().to_dict(),
        "n_by_year": {int(k): int(n) for k, n in meta["pub_year"].value_counts().sort_index().items()},
        "for_level1": for_distribution(meta, "for_level1"),
        "for_level2": for_distribution(meta, "for_level2"),
        "concept_source": "concepts_relevant", "concept_min_relevance": MIN_RELEVANCE,
        "sampling": "fixed seed, disjoint replicates", "seed": SEED,
        **entropy_replicates(concepts, reps),
    }
    # Label-free precision: LLM judge on a stratified (SOLR-score band) sample. Hand-scored docs are judged too, so the
    # dashboard can show judge-vs-human agreement. A judge failure must not throw away the rest of a costly run.
    if not a.skip_judge and kept:
        lab = read_labels()
        hand = lab[(lab["search_name"] == search.search_name) & (lab["score"] != "")]["doc_id"].tolist()
        try:
            jm, _ = judge_version(search.search_name, v.version, meta, search.relevance_definition, search.scoring_guide,
                                  per_band=a.judge_per_band, extra_ids=hand)
            metrics |= jm
        except JudgeError as e:
            metrics["judge_error"] = str(e)
            print(f"WARNING: judge skipped ({e}). Rerun with --skip-judge to silence, or fix the key and rerun.")
    # Embeddings of a seeded sample (same 5,000 cap as entropy) and cosine to the sample centroid
    prev_dir = None
    idx = [x.version for x in search.versions].index(v.version)
    if idx > 0:
        prev_dir = Path("data/interim") / search.search_name / search.versions[idx - 1].version
    if not a.skip_embed and kept:
        emb, missing = fetch_embeddings(sample)
        cos, centroid = cosine_to_centroid(emb)
        emb.to_parquet(out_dir / "embeddings.parquet", index=False)
        scores = cos.rename_axis("id").reset_index()
        metrics |= {"n_embedded": len(emb), "n_embedding_missing": len(missing), **cosine_summary(cos)}
        anchors = search.embedding_topic_definition
        if anchors:
            anchors = [anchors] if isinstance(anchors, str) else anchors
            d = definition_scores(emb, anchors)
            scores = scores.merge(d, on="id", validate="1:1")
            metrics |= {k.replace("cos_centroid", "cos_def"): x
                        for k, x in cosine_summary(d["cos_to_definition"]).items()}
            metrics["def_anchor_share"] = d["best_anchor"].value_counts(normalize=True).sort_index().to_dict()
        scores.to_parquet(out_dir / "cosine_scores.parquet", index=False)
        if anchors:
            try:
                metrics |= add_hyde_scores(search.search_name, v.version, anchors)
            except HydeError as e:
                print(f"WARNING: HyDE skipped ({e}). Fix the Gemini key and rerun, or run: python -m kwq.hyde {a.yaml_path} --version {v.version}")
        np.save(out_dir / "centroid.npy", centroid)
        map2d(search.search_name, v.version)  # cache UMAP coordinates now so the dashboard stays fast
        if prev_dir is not None and (prev_dir / "centroid.npy").exists():
            metrics["centroid_cosine_vs_prev"] = float(centroid @ np.load(prev_dir / "centroid.npy"))
    # Overlap with the previous version in the YAML, if it has been run
    if prev_dir is not None and (prev_dir / "docs.parquet").exists():
        metrics |= overlap(set(kept), set(pd.read_parquet(prev_dir / "docs.parquet", columns=["id"])["id"]))
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str))
    print(f"{search.search_name}/{v.version}: {len(raw):,} SOLR hits -> {len(kept):,} docs ({n_not_in_gbq:,} not in BigQuery, rest dropped by FoR filters); "
          f"entropy={metrics['concept_entropy']}")


if __name__ == "__main__":
    main()
