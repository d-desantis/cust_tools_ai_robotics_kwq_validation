# What nova-kwq-refine does for evaluation, and what we could take

Source: `~/ds-projects/nova-projects/nova-kwq-refine` (TypeScript). Read: `packages/kwq-refine/src/metrics/*`, `plugins/lucerank.ts`, `engine/stopping.ts`, `bench/scripts/lib/{evaluate-iteration,target-set-builder,human-baseline}.ts`, `docs/vision.md`. I did NOT read the `nova-ranker` repo itself, so the Lucerank internals below come from this repo's description of it. No code has been changed here.

## The one-paragraph version

nova-kwq-refine replaces our human spot-check with an LLM judge (Lucerank) and adds a recall number by comparing each query's results against a frozen list of known-relevant papers (the "target set"). Precision, recall and F1 then come out automatically every iteration, and Jaccard overlap between consecutive iterations decides when to stop. We have the human labels and the Jaccard; we do not have the automatic judge or any recall.

## 1. Lucerank (LLM relevance judge)

**What it is.** "Luce Spectral Reranking" from `nova-ranker`. It splits a pool of documents into overlapping small subsets, asks an LLM to rank each subset against the user's intent, then aggregates the partial rankings into one global order (the I-LSR algorithm, based on the Luce choice model). Every document comes back with a score, `relevanceVotePct` (the fraction of positive votes it received across subsets) and a binary `isRelevant`. Redundant comparisons are meant to average out single-LLM mistakes.

**How the repo uses it for precision** (`plugins/lucerank.ts`, `metrics/stratified-precision.ts`):
1. Cut the result set into score bands (strata) by search rank, 5 bands in the benchmark.
2. Sample N docs per band (25 by default; 100 in the benchmark), pooled into ONE rerank call so scores stay comparable across bands. The reranker is never told which band a doc came from.
3. Per-band precision = relevant / sampled. Overall precision = average of band precisions **weighted by each band's full-corpus doc count** (not sample size).
4. The LLM-refiner is fed: per-band precision, the top irrelevant docs (titles), and any target docs the query missed.

**What this would give us.**
- *Scale.* We hand-score about 20-30 docs per version, giving a Wilson interval of roughly +/-15 points. A judge could score 300-500 docs per version (cost not measured here; the repo tracks `lucerankCostUsd` per run), narrowing the interval a lot. Example: v2 vs v3 differ by almost nothing on every proxy; a 400-doc judged precision per version could tell us whether dropping chapters and books helped, which 20 labels cannot.
- *Where the noise sits.* Our random sample mixes all ranks. Per-band precision would show, for example, "precision is 0.9 in the top SOLR-score band but 0.4 in the tail", which says whether to tighten AND groups (noisy top) or whether the query is fine and only the tail needs a NOT term. The repo's prompt text says exactly this: noisy top band means core terms attract off-topic hits.
- *Weighting.* Doc-count weighting makes the headline number reflect the actual result set, not the sampling budget. Our spot check weights all random docs equally, which is equivalent only if the random sample is proportional, so this mostly matters if we add band sampling.

**Caveats.**
- An LLM judge is a proxy. Our definition has grey zones (SLAM, autonomous vehicles, drones) that the judge will decide differently from Dan. The check: run the judge on the docs Dan already scored and measure agreement (for example, judge relevant vs score 4-5, judge not relevant vs score 1-2). Only trust it if agreement is high, and keep the human sample as the headline.
- Band strata: we store the SOLR score for every hit in `docs.parquet`, so SOLR-score bands are available now. Cosine-to-definition bands exist only for the 5,000-doc embedded sample.
- The repo says the judge is stochastic (`evaluate-iteration.ts` avoids re-running it to avoid a second random draw). Judge noise should be measured by running it twice on the same sample.
- Needs `nova-ranker` (TypeScript, Gemini key) or a Python port; I have not checked what is simplest. Alternative: the same pairwise idea with our own Claude call.

## 2. Precision, recall and F1

**How the repo computes them** (`metrics/precision-recall.ts`):
- Precision = relevant judged docs / judged docs (stratified, see above).
- **Recall = share of a frozen target set that appears in the query's full result IDs.** `|targets found| / |targets|`.
- F-beta = `(1+b^2)·P·R / (b^2·P + R)`, default beta = 1 (F1). Returns 0 if both are 0.
- Also tracks `discoveredCount`: relevant results that are not in the target set (evidence the target list is incomplete rather than that the query is wrong).
- Stop rule: precision >= target AND recall >= target, with a minimum iteration guard.

**The target set** is the key idea (ADR-003, `target-set-builder.ts`). It is built once per topic and then frozen, so versions are compared against the same yardstick. The benchmark builds it from several independent sources:
1. A stratified sample of the query's own SOLR results.
2. Dimensions semantic search using the intent text (top 200).
3. Citation expansion from the top-ranked relevant seeds (papers linked by citation to at least 2 seeds; I read the `citationMinDegree: 2` setting, not the expander code).
4. A Lucerank "consensus" filter: judge all candidates 3 times, keep those called relevant at least 2 of 3 times, cap at 500, ordered by mean vote share.

**What this would give us.** We currently have NO recall, by earlier decision. Example of what it adds: v3 drops 19,818 books/chapters/etc. Precision may rise, but if it also drops 15% of known-relevant papers (say the foundational embodied-AI review that is a book chapter), F1 could fall while precision rises. Only a recall number shows that. It also protects against the over-tightening the refine-kwq skill proposes (each NOT term is a precision gain that risks recall).

**Caveats, important.**
- Recall against a target set is only as good as the target set. Sources 1 and 4 depend on the query being tested, so recall is biased upward; the benchmark partly offsets this with semantic and citation sources that do not depend on the query text. For us, semantic search and citation expansion are the query-independent sources. We have the Dimensions text-embedding Search API available, not yet used.
- Cheapest start with no new infrastructure: Dan's own 4-5 scored docs form a small seed (a handful of docs makes recall very noisy, so treat it as a smoke test, not a score).
- Recall also needs full result IDs for every version, which we already pull (`solr_hits.parquet`); the check is a set intersection, so it costs nothing at run time.

## 3. Jaccard similarity

**How the repo uses it** (`metrics/convergence.ts`): `J(A,B) = |A ∩ B| / |A ∪ B|` between the result IDs of consecutive iterations. At or above 0.85 the query is declared converged and refinement stops. Empty vs empty returns 0 (an empty query is not "converged").

**Where we stand.** We already compute Jaccard vs the previous version (v2 vs v1: 0.624; v3 vs v2: 0.866) plus added/dropped counts. What we could take is the *use*, not the metric: a "has this stopped changing" flag.

**Caution.** Jaccard measures stability, not quality, and is size-asymmetric. v3 is a strict subset of v2, so J = 128,077/147,895 = 0.866, which would count as "converged" at the repo's 0.85 threshold even though a filter was applied. Use it alongside precision/recall, and treat added vs dropped counts as the more informative pair. A useful extra: the Jaccard of the **relevant** docs only (judged or labeled), which says whether a change moved relevant papers, not just noise.

## 4. Other things in the repo worth knowing about (smaller wins)

| Idea | What it does | Fit for us |
|---|---|---|
| **Bottleneck detection** (`plugins/info-theory.ts`) | Runs a count for each AND/OR/NOT node and converts to bits: AND restriction loss, OR inflation gain, NOT exclusion ratio. Flags severe nodes (>6.6 bits). | Cheap and high value: our `count_kwq` already exists, so it is a handful of count-only SOLR calls per version. Would show which term in the 10-term AI list or the robotics group dominates the result set. |
| **Concept mining by band** | Compares concept prevalence in top vs bottom result bands (a location quotient) to suggest boost/ban terms. | We already have concepts and entropy; band comparison would suggest NOT terms from data rather than from hand-labeled titles. |
| **Human baseline cache** | Scores the human-written query once against the frozen target set and caches it. | Our v1 plays this role; the idea is to always report "vs the baseline query on the same yardstick". |

## 5. Suggested order (smallest first; nothing is built)

1. **Bottleneck counts per query node** (no new data or dependency, tells us why a query is big).
2. **Judge calibration**: run an LLM judge on Dan's already-scored v2/v3 docs and measure agreement. This is the gate for everything judge-based.
3. **Judge on a larger random sample per version** with Wilson interval, reported next to the human number.
4. **Query-independent target set** (semantic search + citation expansion + consensus) and recall/F1.
5. Optional: band-stratified precision and a Jaccard-on-relevant-docs convergence flag.

Open questions for Dan: how much LLM spend is acceptable per version; whether recall against a machine-built target set is trusted enough to drive query choices, or only to flag problems.
