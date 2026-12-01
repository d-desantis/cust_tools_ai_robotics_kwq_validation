"""Per-run metrics. Entropy follows CONCEPT_ENTROPY.md so it is comparable to the reference taxonomies."""
import numpy as np
import pandas as pd

# 0.5 because we read concepts_relevant (pre-filtered to >= 0.5). The reference taxonomy entropies
# in data/references used 0.3, so they are NOT directly comparable to entropy computed here.
MIN_RELEVANCE = 0.5
MAX_CONCEPTS_PER_DOC = 25
MAX_DOCS = 5000

# ---------------------------------------------------------------------------------------------
# RANDOMNESS NOTE (kwq runs only): sampling uses a FIXED SEED on purpose, so that
#   (a) re-running a version reproduces identical metrics,
#   (b) the spot-check sample does not reshuffle while you are labeling it, and
#   (c) any odd number can be reproduced when debugging.
# A seeded draw is still a random sample with respect to document content; the seed only
# fixes WHICH docs are drawn. Sampling noise is NOT hidden: N_REPLICATES disjoint samples of
# MAX_DOCS docs are drawn and entropy is reported as their mean with min/max.
# The reference-taxonomy entropies (sql/ref_entropy.sql) are different: they use RAND() and
# are intentionally NOT reproducible, because they are computed once and saved.
# ---------------------------------------------------------------------------------------------
SEED = 42
N_REPLICATES = 3


def shannon_entropy_bits(weights: pd.Series | np.ndarray) -> float:
    w = np.asarray(weights, dtype=float)
    w = w[w > 0]
    p = w / w.sum()
    return float(-(p * np.log2(p)).sum())


def concept_entropy(concepts: pd.DataFrame, ids: list[str], seed: int = SEED) -> dict:
    """Entropy of pooled concept relevance over a random sample of <= MAX_DOCS docs.

    `concepts` columns: id, concept, relevance (already >= MIN_RELEVANCE).
    """
    rng = np.random.default_rng(seed)
    sample = ids if len(ids) <= MAX_DOCS else list(rng.choice(ids, MAX_DOCS, replace=False))
    c = concepts[concepts["id"].isin(sample) & (concepts["relevance"] >= MIN_RELEVANCE)]
    c = c.sort_values(["id", "relevance"], ascending=[True, False]).groupby("id").head(MAX_CONCEPTS_PER_DOC)
    pooled = c.groupby("concept")["relevance"].sum()
    if pooled.empty:
        return {"concept_entropy": None, "n_distinct_concepts": 0, "n_docs_sampled": len(sample), "n_docs_with_concepts": 0}
    return {
        "concept_entropy": shannon_entropy_bits(pooled),
        "n_distinct_concepts": int(len(pooled)),
        "n_docs_sampled": len(sample),
        "n_docs_with_concepts": int(c["id"].nunique()),
        "top_concepts": pooled.sort_values(ascending=False).head(25).round(3).to_dict(),
    }


def replicate_samples(ids: list[str], n_rep: int = N_REPLICATES, size: int = MAX_DOCS, seed: int = SEED) -> list[list[str]]:
    """Disjoint fixed-seed random samples of `size` docs (fewer/smaller if there are not enough docs).

    reps[0] is the primary sample: it is also the one used for embeddings and the spot-check.
    """
    perm = list(np.random.default_rng(seed).permutation(ids))
    n_full = len(perm) // size
    if n_full == 0:
        return [perm]
    return [perm[i * size:(i + 1) * size] for i in range(min(n_rep, n_full))]


def entropy_replicates(concepts: pd.DataFrame, reps: list[list[str]]) -> dict:
    """Entropy per replicate sample; reported value is the mean, with the replicate spread alongside."""
    results = [concept_entropy(concepts, r) for r in reps]
    vals = [r["concept_entropy"] for r in results if r["concept_entropy"] is not None]
    return {**results[0], "concept_entropy": float(np.mean(vals)) if vals else None,
            "concept_entropy_reps": vals, "concept_entropy_min": min(vals, default=None),
            "concept_entropy_max": max(vals, default=None), "n_replicates": len(reps)}


def for_distribution(meta: pd.DataFrame, col: str) -> dict:
    return meta[col].explode().dropna().value_counts().to_dict()


def overlap(ids: set[str], prev: set[str]) -> dict:
    inter, union = len(ids & prev), len(ids | prev)
    return {"jaccard_vs_prev": inter / union if union else None,
            "added_vs_prev": len(ids - prev), "dropped_vs_prev": len(prev - ids)}
