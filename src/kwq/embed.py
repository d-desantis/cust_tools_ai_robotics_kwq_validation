"""Stored Dimensions text embeddings (Bulk API) and cosine-to-centroid outlier scores.

Uses only Bulk vectors so every vector comes from the same model/mode (the skill notes that
Bulk vs Encode comparability is unverified). Needs DS_API_KEY and DS_API_BASE_URL in .env;
values are never printed.
"""
import os
import time

import numpy as np
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv(".env")

VERSION = "prodPubs02"  # valid publications index (API 400 lists valid values; prodPubs01 was retired)
DIM = 768
PAGE_SIZE = 300
MAX_RETRIES = 4
# Which docs get embedded is decided in run.py: the primary fixed-seed sample (reps[0] from
# metrics.replicate_samples). See the RANDOMNESS NOTE in metrics.py for why the seed is fixed.


class EmbedError(RuntimeError):
    """Sanitised embedding API failure (no key in the message)."""


def _post_bulk(keys: list[str]) -> dict:
    base = os.environ["DS_API_BASE_URL"].rstrip("/")
    headers = {"X-API-KEY": os.environ["DS_API_KEY"], "Content-Type": "application/json"}
    payload = {"data_type": "publications", "version": VERSION, "keys": keys, "dim": DIM,
               "return_data": True, "return_metadata": False}
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = requests.post(f"{base}/bulk", headers=headers, json=payload, timeout=120)
        except requests.RequestException:
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 200:
            return r.json()["body"]
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** attempt)
            continue
        raise EmbedError(f"Bulk embeddings HTTP {r.status_code}: {r.text[:500]}")
    raise EmbedError(f"Bulk embeddings failed after {MAX_RETRIES} attempts")


def fetch_embeddings(ids: list[str]) -> tuple[pd.DataFrame, list[str]]:
    """Return (DataFrame[id, emb_000..emb_767], missing_ids). Results are joined by key, not position."""
    rows, missing = [], []
    for i in range(0, len(ids), PAGE_SIZE):
        body = _post_bulk(ids[i:i + PAGE_SIZE])
        if body.get("next_token") is not None:
            raise EmbedError("Paged Bulk response (next_token) is not handled for 300-key chunks")
        for v in body["vectors"]:
            vec = next(x for x in v["data"].values() if isinstance(x, list) and x and isinstance(x[0], (int, float)))
            rows.append((v["key"], vec))
        missing.extend(body.get("missing_keys", []))
    vecs = pd.DataFrame(np.array([r[1] for r in rows], dtype="float32"),
                        columns=[f"emb_{j:03d}" for j in range(DIM)])
    return pd.concat([pd.Series([r[0] for r in rows], name="id"), vecs], axis=1), missing


ENCODE_TASK = "clustering"  # verified: Encode "clustering" vectors match stored Bulk vectors (mean cos 0.985)


def encode_texts(texts: list[str]) -> np.ndarray:
    """Encode short texts (e.g. topic anchors) with the Encode API; returns unit vectors in input order."""
    base = os.getenv("DS_API_ENCODE_BASE_URL", "https://api.digital-science.com/text-embeddings-encode/v1").rstrip("/")
    headers = {"X-API-KEY": os.environ["DS_API_KEY"], "Content-Type": "application/json"}
    out = []
    for i in range(0, len(texts), 32):  # Encode accepts at most 32 texts per call
        r = requests.post(f"{base}/encode", headers=headers, timeout=120,
                          json={"task": ENCODE_TASK, "texts": [t[:2000] for t in texts[i:i + 32]], "dim": DIM})
        if r.status_code != 200:
            raise EmbedError(f"Encode HTTP {r.status_code}: {r.text[:500]}")
        out.extend(r.json()["body"]["embeddings"])
    return _unit(np.array(out, dtype="float32"))


def definition_scores(emb: pd.DataFrame, anchors: list[str]) -> pd.DataFrame:
    """Per-doc max cosine to any positive-only topic anchor, plus which anchor won (0-based)."""
    A = encode_texts([" ".join(a.split()) for a in anchors])
    X = _unit(emb.drop(columns="id").to_numpy(dtype="float32"))
    sims = X @ A.T
    return pd.DataFrame({"id": emb["id"].values, "cos_to_definition": sims.max(1),
                         "best_anchor": sims.argmax(1)})


def _unit(x: np.ndarray) -> np.ndarray:
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def cosine_to_centroid(emb: pd.DataFrame) -> tuple[pd.Series, np.ndarray]:
    """Cosine of each doc to the sample centroid. Low values flag likely off-topic outliers."""
    X = _unit(emb.drop(columns="id").to_numpy(dtype="float32"))
    centroid = _unit(X.mean(axis=0))
    return pd.Series(X @ centroid, index=emb["id"].values, name="cosine_to_centroid"), centroid


def cosine_summary(cos: pd.Series) -> dict:
    return {
        "cos_centroid_mean": float(cos.mean()), "cos_centroid_median": float(cos.median()),
        "cos_centroid_p05": float(cos.quantile(0.05)), "cos_centroid_p95": float(cos.quantile(0.95)),
        "cos_centroid_std": float(cos.std()),
    }
