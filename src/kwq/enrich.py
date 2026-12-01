"""Fetch publication metadata and concepts from GBQ for a list of ids."""
from pathlib import Path

import pandas as pd
from google.cloud import bigquery

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"
# BigQuery scans the whole column regardless of how many ids are passed (dry run: same GB for
# 5k or 237k ids), so cost is per query. Keep chunks large: 250k ids is ~4.5 MB, under the 10 MB request limit.
CHUNK = 250_000


def _query(sql_file: str, ids: list[str], **params) -> pd.DataFrame:
    client = bigquery.Client()
    sql = (SQL_DIR / sql_file).read_text()
    out = []
    for i in range(0, len(ids), CHUNK):
        qp = [bigquery.ArrayQueryParameter("ids", "STRING", ids[i:i + CHUNK])]
        qp += [bigquery.ScalarQueryParameter(k, "FLOAT64", v) for k, v in params.items()]
        out.append(client.query(sql, job_config=bigquery.QueryJobConfig(query_parameters=qp)).to_dataframe())
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def get_metadata(ids: list[str]) -> pd.DataFrame:
    return _query("doc_metadata.sql", ids)


def get_concepts(ids: list[str], min_relevance: float = 0.5) -> pd.DataFrame:
    return _query("doc_concepts.sql", ids, min_relevance=min_relevance)
