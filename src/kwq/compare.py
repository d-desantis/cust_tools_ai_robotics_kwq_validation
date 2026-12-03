"""Step 4: version comparison, spot-check sampling, labels, precision and LLM-feedback export.

All paths hang off KWQ_DATA_ROOT (default "data") so the code can be tested against a scratch folder.

Layout read here (written by kwq.run):
  <root>/interim/<search>/<version>/{metrics.json, docs.parquet, cosine_scores.parquet, embeddings.parquet}
Layout written here:
  <root>/results/labels.csv                      (one row per search_name + doc_id; latest label wins)
  <root>/interim/<search>/<version>/map2d.parquet (cached UMAP coordinates)
  <root>/results/llm_feedback_<search>_<version>.md

RANDOMNESS NOTE: the spot-check sample uses a FIXED seed derived from "<search>/<version>" (see sample_seed),
so the sample does not reshuffle while you are labeling it. Each version gets a different, but stable, sample,
so queries are not tuned against docs already labeled for an earlier version. See also metrics.py.
The closest/farthest-from-centroid docs are NOT random: they are chosen deterministically for spread and are excluded
from the precision estimate (precision uses selection_type == "random" only).
"""
import hashlib
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

# Relevance is scored 1-5 by hand (5 = clearly on-topic, 1 = unrelated); blank = unanswered. For precision and the
# cosine-vs-label check the score is collapsed to a group: 4-5 relevant, 1-2 not relevant, 3 borderline (counted
# separately and left out of precision). Change these two constants to move the cut-offs.
SCORE_MIN, SCORE_MAX = 1, 5
RELEVANT_MIN = 4
NOT_RELEVANT_MAX = 2
LABEL_COLS = ["search_name", "version", "doc_id", "doc_type", "score", "note", "labeled_at"]
DEFAULT_FRAC = 0.2
DEFAULT_MAX_N = 20  # N: RANDOM docs per round; 20% of a 5,000-doc sample would be 1,000 docs, far too many
# Extra, deliberately NON-random docs for more spread: the docs closest to / farthest from the version's centroid
# (by cosine_to_centroid). They are for qualitative insight and are EXCLUDED from precision (see precision_table).
DEFAULT_N_CLOSEST = 5
DEFAULT_N_FARTHEST = 5
SELECTION_TYPES = ("random", "closest", "farthest")


def root() -> Path:
    return Path(os.getenv("KWQ_DATA_ROOT", "data"))


def _vkey(v: str) -> int:
    return int(re.sub(r"\D", "", v) or 0)


# ----------------------------------------------------------------------------- versions & metrics
def list_searches() -> list[str]:
    base = root() / "interim"
    return sorted(p.name for p in base.iterdir() if p.is_dir()) if base.exists() else []


def list_versions(search_name: str) -> list[str]:
    base = root() / "interim" / search_name
    return sorted((p.name for p in base.iterdir() if (p / "metrics.json").exists()), key=_vkey) if base.exists() else []


def _metrics(search_name: str, version: str) -> dict:
    import json
    return json.loads((root() / "interim" / search_name / version / "metrics.json").read_text())


def load_metrics(search_name: str) -> pd.DataFrame:
    """One row per version with the headline numbers."""
    rows = []
    for v in list_versions(search_name):
        m = _metrics(search_name, v)
        by_type = m.get("n_by_type", {})
        rows.append({
            "version": v, "n_solr_hits": m.get("n_solr_hits"), "n_docs": m.get("n_docs"),
            "n_publication": by_type.get("publication", 0), "n_patent": by_type.get("patent", 0),
            "concept_entropy": m.get("concept_entropy"), "entropy_min": m.get("concept_entropy_min"),
            "entropy_max": m.get("concept_entropy_max"), "n_replicates": m.get("n_replicates"),
            "n_distinct_concepts": m.get("n_distinct_concepts"),
            "cos_centroid_mean": m.get("cos_centroid_mean"), "cos_def_mean": m.get("cos_def_mean"),
            "cos_def_p05": m.get("cos_def_p05"),
            "cos_hyde_mean": m.get("cos_hyde_mean"), "cos_hyde_p05": m.get("cos_hyde_p05"), "jaccard_vs_prev": m.get("jaccard_vs_prev"),
            "added_vs_prev": m.get("added_vs_prev"), "dropped_vs_prev": m.get("dropped_vs_prev"),
            "centroid_cosine_vs_prev": m.get("centroid_cosine_vs_prev"),
            "judge_precision": m.get("judge_precision"), "judge_ci_low": m.get("judge_ci_low"),
            "judge_ci_high": m.get("judge_ci_high"), "judge_n": m.get("judge_n"),
        })
    return pd.DataFrame(rows)


def load_distribution(search_name: str, key: str) -> pd.DataFrame:
    """Long table (version, name, count) for a dict metric: n_by_type, n_by_year, for_level1, for_level2."""
    rows = [{"version": v, "name": k, "count": c} for v in list_versions(search_name)
            for k, c in _metrics(search_name, v).get(key, {}).items()]
    return pd.DataFrame(rows, columns=["version", "name", "count"])


def load_judge_bands(search_name: str) -> pd.DataFrame:
    """Long table (one row per version x SOLR-score band) of the LLM judge's per-band precision. Empty if no version was judged."""
    rows = [{"version": v, **b} for v in list_versions(search_name) for b in _metrics(search_name, v).get("judge_bands", [])]
    return pd.DataFrame(rows)


JUDGE_MIN_CALIBRATION_N = 20  # below this many docs scored by both, judge-vs-human agreement is shown as "uncalibrated"


def judge_vs_human(search_name: str) -> dict:
    """How well the LLM judge agrees with Dan's hand scores, on docs scored by both (uses the latest judge_id seen in the metrics).

    Needs the hand-scored docs to have judge scores: they are judged on the next kwq.run, or at once with
    `uv run python -m kwq.judge <yaml>`. Returns n, spearman, relevance_agreement (4-5 vs 1-2 decisions only, score 3 on
    either side left out), within_one (|judge - human| <= 1) and status ("none" / "uncalibrated" / "calibrated").
    """
    jids = [m["judge_id"] for v in list_versions(search_name) if (m := _metrics(search_name, v)).get("judge_id")]
    out = {"n": 0, "status": "none", "spearman": None, "relevance_agreement": None, "n_decisive": 0, "within_one": None}
    p = root() / "judgments" / search_name / "judgments.parquet"
    if not jids or not p.exists():
        return out
    j = pd.read_parquet(p)
    j = j[j["judge_id"] == jids[-1]].drop_duplicates("doc_id", keep="last").set_index("doc_id")["score"]
    lab = read_labels()
    lab = lab[(lab["search_name"] == search_name) & (lab["score"] != "")]
    h = pd.to_numeric(lab.set_index("doc_id")["score"], errors="coerce")
    both = pd.DataFrame({"human": h, "judge": j}).dropna()
    out["n"] = len(both)
    if both.empty:
        return out
    out["status"] = "calibrated" if len(both) >= JUDGE_MIN_CALIBRATION_N else "uncalibrated"
    out["within_one"] = float(((both["human"] - both["judge"]).abs() <= 1).mean())
    if both["human"].nunique() > 1 and both["judge"].nunique() > 1:
        out["spearman"] = float(np.corrcoef(rankdata(both["human"]), rankdata(both["judge"]))[0, 1])
    dec = both[(both["human"] != 3) & (both["judge"] != 3)]
    out["n_decisive"] = len(dec)
    if len(dec):
        out["relevance_agreement"] = float(((dec["human"] >= RELEVANT_MIN) == (dec["judge"] >= RELEVANT_MIN)).mean())
    return out


def reference_bands(path: str | Path | None = None) -> pd.DataFrame:
    """Median and 5th-95th percentile of per-category entropy for each reference taxonomy.

    5th-95th (not min-max) because OpenAlex has 21k categories and its min-max spans the whole chart.
    """
    path = Path(path) if path else Path("data/references/reference_entropy_min0.5.parquet")
    if not path.exists():
        return pd.DataFrame(columns=["taxonomy", "median", "p05", "p95", "n_categories"])
    d = pd.read_parquet(path).groupby("taxonomy")["concept_distribution_entropy"]
    return pd.DataFrame({"median": d.median(), "p05": d.quantile(0.05), "p95": d.quantile(0.95),
                         "n_categories": d.size()}).reset_index()


# ----------------------------------------------------------------------------- labels
def labels_path() -> Path:
    return root() / "results" / "labels.csv"


def read_labels() -> pd.DataFrame:
    p = labels_path()
    if not p.exists():
        return pd.DataFrame(columns=LABEL_COLS)
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    if "score" not in df.columns and "label" in df.columns:
        # Old binary format (relevant / not_relevant / unsure). No score is invented: it is left blank (unanswered) and the
        # old judgement is kept in the note so it can be re-scored 1-5. Converted on read; the file is rewritten on next save.
        df["note"] = ("[old label: " + df["label"] + "] " + df["note"]).str.strip()
        df["score"] = ""
        df = df.drop(columns="label")
    return df[LABEL_COLS]


def parse_score(value) -> int | None:
    """'' / None -> None (unanswered); 1-5 (also '4', '4.0') -> int; anything else raises ValueError."""
    if value is None or (isinstance(value, float) and math.isnan(value)) or str(value).strip() == "":
        return None
    try:
        f = float(str(value).strip())
    except ValueError:
        raise ValueError(f"score must be a whole number {SCORE_MIN}-{SCORE_MAX} or blank, got {value!r}") from None
    if f != int(f) or not SCORE_MIN <= int(f) <= SCORE_MAX:
        raise ValueError(f"score must be a whole number {SCORE_MIN}-{SCORE_MAX} or blank, got {value!r}")
    return int(f)


def save_label(search_name: str, version: str, doc_id: str, doc_type: str, score, note: str = "") -> None:
    """Upsert one score. Keyed by (search_name, doc_id): a doc keeps one score across versions (latest wins).

    `version` records where the score was last set. A blank score with no note removes the row; a blank score with a
    note keeps the note (the doc still counts as unanswered).
    """
    score = parse_score(score)
    df = read_labels()
    df = df[~((df["search_name"] == search_name) & (df["doc_id"] == doc_id))]
    if score is not None or note:
        df = pd.concat([df, pd.DataFrame([{
            "search_name": search_name, "version": version, "doc_id": doc_id, "doc_type": doc_type,
            "score": "" if score is None else str(score), "note": note or "",
            "labeled_at": datetime.now(timezone.utc).isoformat()}])])
    p = labels_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    df[LABEL_COLS].to_csv(tmp, index=False)
    tmp.replace(p)  # atomic: a crash cannot leave a half-written labels file


# ----------------------------------------------------------------------------- spot-check sample
def sample_seed(search_name: str, version: str) -> int:
    return int(hashlib.md5(f"{search_name}/{version}".encode()).hexdigest()[:8], 16)


def dimensions_url(doc_id: str, doc_type: str = "publication") -> str:
    return f"https://app.dimensions.ai/details/{doc_type}/{doc_id}"


def spot_check_sample(search_name: str, version: str, frac: float = DEFAULT_FRAC, max_n: int | None = DEFAULT_MAX_N,
                      n_closest: int = DEFAULT_N_CLOSEST, n_farthest: int = DEFAULT_N_FARTHEST) -> pd.DataFrame:
    """Spot-check docs for a version, each tagged with `selection_type`: random | closest | farthest.

    Drawn from docs that have embeddings (the primary 5,000-doc sample), so cosine scores and the 2D map exist.
      random    fixed-seed random docs, n = frac * pool size capped at max_n (this is "N")
      closest   the n_closest docs with the highest cosine_to_centroid (most typical of the result set)
      farthest  the n_farthest docs with the lowest cosine_to_centroid (the outliers)
    The closest/farthest docs are chosen from the whole pool, so they do not change when max_n changes; the random docs
    skip them. Rows come back in a fixed shuffled order so a row's position does not reveal its type.
    """
    d = root() / "interim" / search_name / version
    docs = pd.read_parquet(d / "docs.parquet")
    if (d / "cosine_scores.parquet").exists():
        docs = docs.merge(pd.read_parquet(d / "cosine_scores.parquet"), on="id", how="inner", validate="1:1")
    closest = farthest = docs.iloc[0:0]
    if "cosine_to_centroid" in docs and (n_closest or n_farthest):
        ranked = docs.sort_values(["cosine_to_centroid", "id"], ascending=[False, True], kind="mergesort")
        closest = ranked.head(max(n_closest, 0))
        farthest = ranked[~ranked["id"].isin(closest["id"])].tail(max(n_farthest, 0))  # tiny pools: closest wins overlaps
    extremes = set(closest["id"]) | set(farthest["id"])
    # RANDOM docs: NESTED sample = first n of one fixed permutation of the whole pool (skipping the extremes), so raising
    # max_n from 20 to 40 keeps the same first 20 docs (already labeled) and just adds 20 more, and changing the number of
    # closest/farthest docs does not reshuffle the random docs. Labeling rounds therefore accumulate instead of starting over.
    n = max(1, round(frac * (len(docs) - len(extremes))))
    if max_n:
        n = min(n, max_n)
    order = np.random.default_rng(sample_seed(search_name, version)).permutation(len(docs))
    shuffled = docs.iloc[order]
    rand = shuffled[~shuffled["id"].isin(extremes)].head(n)
    s = pd.concat([rand.assign(selection_type="random"), closest.assign(selection_type="closest"),
                   farthest.assign(selection_type="farthest")])
    s = s.sample(frac=1, random_state=sample_seed(search_name, version) + 1).copy()  # fixed display shuffle
    s["url"] = [dimensions_url(i, t) for i, t in zip(s["id"], s["doc_type"])]
    lab = read_labels()
    lab = lab[lab["search_name"] == search_name].set_index("doc_id")
    sc = pd.to_numeric(s["id"].map(lab["score"]), errors="coerce")  # NaN = unanswered
    s["score"] = sc
    # group derived from the score; NaN compares False everywhere, so unanswered stays ""
    s["label"] = np.select([sc >= RELEVANT_MIN, sc <= NOT_RELEVANT_MAX, (sc > NOT_RELEVANT_MAX) & (sc < RELEVANT_MIN)],
                           ["relevant", "not_relevant", "borderline"], default="")
    s["note"] = s["id"].map(lab["note"]).fillna("")
    return s.reset_index(drop=True)


# ----------------------------------------------------------------------------- precision & proxy checks
def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def precision_table(search_name: str, frac: float = DEFAULT_FRAC, max_n: int | None = DEFAULT_MAX_N,
                    n_closest: int = DEFAULT_N_CLOSEST, n_farthest: int = DEFAULT_N_FARTHEST) -> pd.DataFrame:
    """Estimated precision per version from labeled docs that are in THAT version's own RANDOM sample.

    Labels are reused across versions (a doc labeled for v1 counts in v2 if it is in v2's sample), but only docs in the
    version's random sample count, so each estimate stays a random sample of that version's results. The closest/farthest
    docs are NOT random (picked for being extreme) and are excluded here; see strata_table for them. Score 3
    (borderline) is excluded from precision and reported separately; mean_score uses every scored random doc incl. 3s.
    """
    rows = []
    for v in list_versions(search_name):
        s = spot_check_sample(search_name, v, frac, max_n, n_closest, n_farthest)
        s = s[s["selection_type"] == "random"]
        rel, notrel = int((s["label"] == "relevant").sum()), int((s["label"] == "not_relevant").sum())
        border = int((s["label"] == "borderline").sum())
        n = rel + notrel
        lo, hi = wilson_interval(rel, n)
        rows.append({"version": v, "n_sample": len(s), "n_scored": n + border,
                     "n_relevant": rel, "n_not_relevant": notrel, "n_borderline": border,
                     "precision": rel / n if n else float("nan"), "ci_low": lo, "ci_high": hi,
                     "mean_score": float(s["score"].mean()) if s["score"].notna().any() else float("nan")})
    return pd.DataFrame(rows)


def strata_table(search_name: str, frac: float = DEFAULT_FRAC, max_n: int | None = DEFAULT_MAX_N,
                 n_closest: int = DEFAULT_N_CLOSEST, n_farthest: int = DEFAULT_N_FARTHEST) -> pd.DataFrame:
    """Mean score by selection type per version. DESCRIPTIVE only: the extremes are not random, so do not read it as precision.

    If centroid distance tracks relevance you expect mean(closest) > mean(random) > mean(farthest).
    """
    rows = []
    for v in list_versions(search_name):
        s = spot_check_sample(search_name, v, frac, max_n, n_closest, n_farthest)
        for t in SELECTION_TYPES:
            g = s[s["selection_type"] == t]
            rows.append({"version": v, "selection_type": t, "n_docs": len(g), "n_scored": int(g["score"].notna().sum()),
                         "mean_score": float(g["score"].mean()) if g["score"].notna().any() else float("nan")})
    return pd.DataFrame(rows)


def class_table(search_name: str, frac: float = DEFAULT_FRAC, max_n: int | None = DEFAULT_MAX_N,
                n_closest: int = DEFAULT_N_CLOSEST, n_farthest: int = DEFAULT_N_FARTHEST) -> pd.DataFrame:
    """Mean score by publication type (article, proceeding, ...), pooling the RANDOM docs of every version, one row per doc.

    Tests hunches like "conference proceedings are unreliable". n is small after a few rounds of 20 labels, so read the
    n_scored column before believing a mean.
    """
    parts = [spot_check_sample(search_name, v, frac, max_n, n_closest, n_farthest) for v in list_versions(search_name)]
    parts = [p[p["selection_type"] == "random"] for p in parts if "pub_class" in p]
    if not parts:
        return pd.DataFrame(columns=["pub_class", "n_docs", "n_scored", "mean_score", "share_scored_4_5"])
    d = pd.concat(parts).drop_duplicates("id")
    g = d.groupby(d["pub_class"].fillna("unknown"))
    return pd.DataFrame({"n_docs": g.size(), "n_scored": g["score"].count(), "mean_score": g["score"].mean(),
                         "share_scored_4_5": g["score"].apply(lambda s: float((s.dropna() >= RELEVANT_MIN).mean()) if s.notna().any() else float("nan"))}
                        ).reset_index().sort_values("n_docs", ascending=False)


def proxy_auc(sample: pd.DataFrame, min_per_class: int = 3) -> dict:
    """Does a LOW cosine score identify 'not_relevant' docs? AUC 0.5 = no signal, 1.0 = perfect.

    Computed on labeled docs in the sample (relevant vs not_relevant). None if a class has too few labels.
    """
    lab = sample[sample["label"].isin(["relevant", "not_relevant"])]
    y = (lab["label"] == "not_relevant").to_numpy()
    out = {"n_relevant": int((~y).sum()), "n_not_relevant": int(y.sum())}
    for col in ("cosine_to_centroid", "cos_to_definition", "cos_to_hyde_centroid"):
        if col not in lab or y.sum() < min_per_class or (~y).sum() < min_per_class:
            out[col] = None
            continue
        ranks = rankdata(-lab[col].to_numpy())  # high rank = low cosine
        out[col] = float((ranks[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum()))
    return out


# ----------------------------------------------------------------------------- 2D map
def map2d(search_name: str, version: str) -> pd.DataFrame:
    """UMAP coordinates of the embedded sample, cached to map2d.parquet. Fixed random_state (reproducible layout)."""
    d = root() / "interim" / search_name / version
    cache = d / "map2d.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    import umap  # slow import (numba), so only when needed
    emb = pd.read_parquet(d / "embeddings.parquet")
    X = emb.drop(columns="id").to_numpy(dtype="float32")
    # compatibility_layout=True keeps the legacy layout (same maps as before); n_jobs=1 is what random_state forces anyway,
    # set explicitly so umap does not warn about overriding -1.
    xy = umap.UMAP(n_neighbors=15, min_dist=0.1, metric="cosine", random_state=42, n_jobs=1,
                   compatibility_layout=True).fit_transform(X)
    out = pd.DataFrame({"id": emb["id"].values, "x": xy[:, 0], "y": xy[:, 1]})
    out.to_parquet(cache, index=False)
    return out


N_CLUSTERS = 20          # fixed k: rudimentary on purpose; 20 regions is readable on a 4.5k-point map
OUTLIER_FRAC = 0.25      # label the farthest 25% of clusters (at least 1)
N_LABEL_TERMS = 4


def _label_terms(titles: list[str], n_terms: int = N_LABEL_TERMS) -> list[str]:
    """c-TF-IDF over one 'document' per cluster: terms frequent in this cluster's titles and rare in the other clusters."""
    from sklearn.feature_extraction.text import CountVectorizer
    tf = CountVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2).fit(titles)
    counts = tf.transform(titles).toarray().astype(float)
    idf = np.log(1 + counts.sum() / len(titles) / np.maximum(counts.sum(0), 1))
    scores = counts / np.maximum(counts.sum(1, keepdims=True), 1) * idf
    vocab = tf.get_feature_names_out()
    out = []
    for row in scores:
        picked, words = [], set()
        for j in row.argsort()[::-1]:
            t = vocab[j]
            if row[j] <= 0 or len(picked) == n_terms:
                break
            if not words & set(t.split()):  # skip 'learning' after 'reinforcement learning'
                picked.append(t)
                words |= set(t.split())
        out.append(", ".join(picked))
    return out


def cluster_labels(search_name: str, version: str) -> pd.DataFrame:
    """KMeans clusters of the embedded sample with a title-term label each.

    Columns: cluster, n, dist (cosine distance of the cluster centroid to the sample centroid, so high = far from the typical
    doc of this version), label, x, y (median UMAP position), outlying (True for the farthest OUTLIER_FRAC of clusters).
    Assignments are cached in clusters.parquet (fixed random_state), so labels stay stable between dashboard reloads.
    """
    from sklearn.cluster import KMeans
    d = root() / "interim" / search_name / version
    emb = pd.read_parquet(d / "embeddings.parquet")
    X = emb.drop(columns="id").to_numpy(dtype="float32")
    X = X / np.linalg.norm(X, axis=1, keepdims=True)
    cache = d / "clusters.parquet"
    if cache.exists() and len(pd.read_parquet(cache)) == len(emb):
        assign = pd.read_parquet(cache)
    else:
        k = min(N_CLUSTERS, len(emb))
        assign = pd.DataFrame({"id": emb["id"].values, "cluster": KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(X)})
        assign.to_parquet(cache, index=False)
    center = np.load(d / "centroid.npy")
    titles = pd.read_parquet(d / "docs.parquet", columns=["id", "title"]).drop_duplicates("id")
    g = assign.merge(titles, on="id", how="left").merge(map2d(search_name, version), on="id", how="left")
    ids = sorted(g["cluster"].unique())
    rows = []
    for c in ids:
        m = (g["cluster"] == c).to_numpy()
        mean = X[m].mean(axis=0)
        rows.append({"cluster": c, "n": int(m.sum()), "dist": float(1 - mean @ center / np.linalg.norm(mean)),
                     "x": float(g.loc[m, "x"].median()), "y": float(g.loc[m, "y"].median())})
    out = pd.DataFrame(rows)
    out["label"] = _label_terms([" ".join(g.loc[g["cluster"] == c, "title"].fillna("")) for c in ids])
    n_out = max(1, math.ceil(OUTLIER_FRAC * len(out)))
    out["outlying"] = out["dist"].rank(ascending=False, method="first") <= n_out
    return out


def map_points(search_name: str, version: str) -> pd.DataFrame:
    """map2d coordinates plus title, pub_year and Dimensions url for EVERY embedded point (so any outlier can be inspected)."""
    xy = map2d(search_name, version)
    docs = pd.read_parquet(root() / "interim" / search_name / version / "docs.parquet", columns=["id", "title", "pub_year", "doc_type"])
    out = xy.merge(docs.drop_duplicates("id"), on="id", how="left")
    out["url"] = [dimensions_url(i, t if isinstance(t, str) else "publication") for i, t in zip(out["id"], out["doc_type"])]
    return out.drop(columns="doc_type")


# ----------------------------------------------------------------------------- LLM feedback export
_STOP = {"AND", "OR", "NOT"}


def query_terms(kwq: str) -> list[str]:
    """Terms from a Boolean kwq: quoted phrases and bare words (wildcards kept), operators dropped."""
    found = re.findall(r'"([^"]+)"|([A-Za-z][\w\-\*]*)', kwq)
    return [p or w for p, w in found if (p or w) not in _STOP]


def matching_terms(text: str, terms: list[str]) -> list[str]:
    out = []
    for t in terms:
        pat = r"\b" + re.escape(t).replace(r"\*", r"\w*").replace(r"\ ", r"[\s\-]+") + (r"\b" if not t.endswith("*") else "")
        if re.search(pat, text, flags=re.I):
            out.append(t)
    return out


def export_llm_feedback(search_name: str, version: str, kwq: str, relevance_definition: str,
                        frac: float = DEFAULT_FRAC, max_n: int | None = DEFAULT_MAX_N,
                        n_closest: int = DEFAULT_N_CLOSEST, n_farthest: int = DEFAULT_N_FARTHEST) -> Path:
    """Write a markdown brief an LLM can use to refine the query: definition, query, precision, labeled examples.

    Precision comes from the random docs only. The example lists include the closest/farthest docs too (tagged), since
    the farthest ones are the most useful source of false positives.
    """
    s = spot_check_sample(search_name, version, frac, max_n, n_closest, n_farthest)
    prec = precision_table(search_name, frac, max_n, n_closest, n_farthest).set_index("version").loc[version]
    terms = query_terms(kwq)

    def lines(df: pd.DataFrame, with_terms: bool) -> str:
        if df.empty:
            return "_none labeled yet_\n"
        out = []
        for r in df.itertuples():
            hit = f" | query terms found in title: {', '.join(matching_terms(r.title or '', terms)) or 'none (matched via abstract/other field)'}" if with_terms else ""
            out.append(f"- [score {int(r.score)}, {r.selection_type}] {r.title} ({r.pub_year}) | cos_to_definition={getattr(r, 'cos_to_definition', float('nan')):.2f}{hit}"
                       + (f" | note: {r.note}" if r.note else ""))
        return "\n".join(out) + "\n"

    md = f"""# Query refinement brief: {search_name} / {version}

## Relevance definition (labeling rubric)
{relevance_definition.strip()}

## Current query ({version})
```
{kwq.strip()}
```

## Measured precision (labels in this version's random sample)
- Scores are 1-5 (5 = clearly on-topic). Relevant = {RELEVANT_MIN}-{SCORE_MAX}, not relevant = {SCORE_MIN}-{NOT_RELEVANT_MAX}, borderline = 3.
- Precision uses only the RANDOM docs. Each example below is tagged random / closest / farthest (the latter two are the docs nearest to and farthest from the result set's centroid, picked on purpose, not random).
- Random sample size: {int(prec.n_sample)} | scored: {int(prec.n_scored)} (relevant {int(prec.n_relevant)}, not relevant {int(prec.n_not_relevant)}, borderline {int(prec.n_borderline)}) | mean score {prec.mean_score:.2f}
- Estimated precision: {prec.precision:.1%} (95% Wilson CI {prec.ci_low:.1%} to {prec.ci_high:.1%})

## False positives (scored {SCORE_MIN}-{NOT_RELEVANT_MAX}): what to exclude or tighten
{lines(s[s['label'] == 'not_relevant'], True)}
## True positives (scored {RELEVANT_MIN}-{SCORE_MAX}): what to keep
{lines(s[s['label'] == 'relevant'].head(20), False)}
## Borderline (scored 3)
{lines(s[s['label'] == 'borderline'], False)}
_Notes: only titles are stored locally, so "terms found in title" is a heuristic; a false positive may match through its abstract.
Ask the LLM for specific NOT terms, phrase changes or FoR filters, and to flag which query branch produced each false positive._
"""
    out = root() / "results" / f"llm_feedback_{search_name}_{version}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md)
    return out
