"""Stratified bands by SOLR relevance score.

SOLR scores every hit (BM25-style term matching), so each version has a score for all of its documents. Bands are
QUANTILES of that score (equal document counts), band 1 = top-scoring 20% ... band 5 = lowest 20%. Quantiles, not raw
score cut-offs, because the raw score changes whenever the query changes: "bottom 20% of this version" is comparable
across versions, "score below 5" is not. SOLR score measures how strongly the TEXT matched the query (term frequency,
how many OR clauses fired), not topical fit, so a band is a way to look at where noise sits, not a quality verdict.

RANDOMNESS NOTE: like metrics.py, sampling uses a FIXED SEED. Each band's documents are put in one fixed order, so raising
`per_band` keeps the docs already drawn (and already judged) and only adds more. The seed fixes WHICH docs are drawn;
the draw is still random with respect to content.
"""
import numpy as np
import pandas as pd

from kwq.metrics import SEED

N_BANDS = 5
PER_BAND = 25


def assign_bands(docs: pd.DataFrame, n: int = N_BANDS) -> pd.DataFrame:
    """Add `solr_band` (1 = highest SOLR score ... n = lowest). Equal-count bands; ties broken by input order."""
    rank = docs["score"].rank(method="first", ascending=False)
    return docs.assign(solr_band=pd.qcut(rank, n, labels=range(1, n + 1)).astype(int))


def band_sample(docs: pd.DataFrame, per_band: int = PER_BAND) -> pd.DataFrame:
    """Fixed-seed random sample of `per_band` docs from every band (docs must already have `solr_band`). Nested in per_band."""
    parts = []
    for band, g in docs.groupby("solr_band"):
        g = g.sort_values("id")  # deterministic order before the seeded permutation
        order = np.random.default_rng(SEED + int(band)).permutation(len(g))
        parts.append(g.iloc[order].head(per_band))
    return pd.concat(parts, ignore_index=True)
