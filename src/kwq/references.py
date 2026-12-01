"""Recompute reference-taxonomy concept entropy with the same settings as kwq runs.

uv run python -m kwq.references --dry-run                 # estimate scan sizes only (free)
uv run python -m kwq.references --taxonomy random for2    # run and save to data/references/
"""
import argparse
from pathlib import Path

import pandas as pd
from google.cloud import bigquery

from kwq.enrich import SQL_DIR
from kwq.metrics import MAX_CONCEPTS_PER_DOC, MAX_DOCS, MIN_RELEVANCE

TAXONOMIES = {"random": "Random (Dimensions Overall)", "for2": "FoR (Lvl. 2)", "openalex2": "OpenAlex (Lvl. 2)"}
OUT = Path("data/references") / f"reference_entropy_min{MIN_RELEVANCE}.parquet"


def build_sql(taxonomy: str, concepts_col: str = "concepts_relevant", min_relevance: float = MIN_RELEVANCE) -> str:
    members = (SQL_DIR / f"ref_members_{taxonomy}.sql").read_text().strip().rstrip(";")
    return (SQL_DIR / "ref_entropy.sql").read_text().format(
        members=members, max_docs=MAX_DOCS, max_concepts=MAX_CONCEPTS_PER_DOC,
        min_relevance=min_relevance, concepts_col=concepts_col)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--taxonomy", nargs="+", choices=TAXONOMIES, default=list(TAXONOMIES))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--concepts-col", default="concepts_relevant", help="use 'concepts' with --min-relevance 0.3 to validate against the old json")
    ap.add_argument("--min-relevance", type=float, default=MIN_RELEVANCE)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    client = bigquery.Client()
    frames = []
    for t in a.taxonomy:
        sql = build_sql(t, a.concepts_col, a.min_relevance)
        if a.dry_run:
            job = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
            gb = job.total_bytes_processed
            print(f"{t:10s} scan estimate: " + (f"{gb / 1e9:7.1f} GB" if gb else "n/a (multi-statement script; dry run gives no estimate)"))
            continue
        df = client.query(sql).to_dataframe().assign(
            taxonomy=TAXONOMIES[t], concepts_col=a.concepts_col, min_relevance=a.min_relevance,
            max_docs=MAX_DOCS, max_concepts=MAX_CONCEPTS_PER_DOC, computed_at=pd.Timestamp.now(tz="UTC").isoformat())
        frames.append(df)
        print(f"{t}: {len(df):,} categories; median entropy {df['concept_distribution_entropy'].median():.2f}")
    if frames:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        new = pd.concat(frames)
        if out.exists():  # merge: replace only the taxonomies just recomputed
            old = pd.read_parquet(out)
            new = pd.concat([old[~old["taxonomy"].isin(new["taxonomy"].unique())], new])
        new.to_parquet(out, index=False)
        print("saved", out, "| taxonomies:", sorted(new["taxonomy"].unique()))


if __name__ == "__main__":
    main()
