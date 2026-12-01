# Concept Distribution Entropy

How the Taxonomy Validator measures how topically focused a category is. The dashboard labels it "experimental".

## 1. What it measures

Each document in Dimensions carries machine-extracted **concepts** (key phrases), each with a **relevance** score between 0 and 1. For a category, we pool the concepts of all its documents and ask: *how spread out is the concept mass?*

- **Low entropy:** a few concepts dominate, so the category is topically focused.
- **High entropy:** the mass is spread over many concepts, so the category is broad, or incoherent (a grab-bag of unrelated documents).

The measure is the Shannon entropy (Shannon, 1948) of the category's concept probability distribution, in bits (log base 2).

> Shannon, C. E. (1948). A Mathematical Theory of Communication. *Bell System Technical Journal*, 27(3), 379–423.

## 2. Definition

For a category $c$ and each concept $k$ appearing in its documents $d \in D_c$:

$$R_{c,k} = \sum_{d \in D_c} \mathrm{relevance}(d, k) \qquad\qquad p_{c,k} = \frac{R_{c,k}}{\sum_{j} R_{c,j}} \qquad\qquad H_c = -\sum_{k} p_{c,k}\,\log_2 p_{c,k}$$

In words: add up each concept's relevance across the category's documents, divide by the grand total so the values form a probability distribution, then take the entropy. Concepts with zero summed relevance are dropped (they contribute 0 to the sum anyway).

### Worked example

A category's pooled concept relevance, three scenarios:

| Scenario | Relevance sums (A, B, C) | p | H (bits) |
|---|---|---|---|
| Mixed | 6, 3, 1 | 0.6, 0.3, 0.1 | 1.30 |
| Focused | 9, 0.5, 0.5 | 0.9, 0.05, 0.05 | 0.57 |
| Uniform | 1, 1, 1 | 1/3 each | 1.58 (= log₂ 3, the maximum for 3 concepts) |

For $K$ distinct concepts, entropy ranges from 0 (one concept) to $\log_2 K$ (perfectly uniform).

## 3. How the pipeline computes it

Function: `generate_concept_distribution_entropy_table` in `pipeline/utils/data_pipeline.py`. Output table: `{taxonomy_id}_concept_distribution_entropy`, with the entropy in column `concept_distribution_entropy`, plus `category_id`, `category_label`, `level`.

Steps:

1. **Sample.** Up to 5,000 documents per category are drawn at random (`ORDER BY RAND()`, parameter `max_n_documents_per_category`). For hierarchical taxonomies, documents are first rolled up to every ancestor category with the recursive CTE, so a parent's sample includes its descendants' documents.
2. **Join to Dimensions.** Concepts come from `dimensions-ai.data_analytics.publications`, `.grants` and `.patents` (matched on `document_id`). Document IDs that match none of these contribute nothing.
3. **Filter concepts per document.** Keep concepts with relevance ≥ **0.3** (`min_relevance_threshold`), then keep only each document's top **25** by relevance (`max_concepts_per_document`).
4. **Aggregate and compute** $H_c$ in BigQuery as defined above (`probability_type="relevance"`).

The metric class is `DimensionsConceptDistributionEntropy` from the `ds-metrics` package (`ds_metrics/metrics/cluster_metrics/concept_metrics.py`). `pipeline/utils/custom_metrics.py` holds an older, publication-only copy and an OpenAlex-concepts variant. `run_entire_pipeline` does not use either; they exist for the comparison notebook (`pipeline/notebooks/04. Taxonomy Entropy Comparison.ipynb`).

`ds-metrics` also supports `probability_type="frequency"` (count documents instead of summing relevance). The pipeline does not use it.

## 4. How the dashboard shows it

On the Taxonomy Overview page:

- A table of all categories sorted by entropy, with the lowest, highest, mean and median summarized.
- For flat taxonomies, a box plot comparing this taxonomy's entropies against reference taxonomies (FoR 1/2 and OpenAlex), loaded from the static file `dashboard/utils/common_taxonomy_entropy_df.json`.
- For hierarchical taxonomies, an expandable table by hierarchy level.

## 5. How to read the result

- **Compare within one taxonomy.** Look for outliers: categories with much higher entropy than their peers are candidates for being too broad or mislabelled; very low entropy may mean a narrow, tightly defined category (or a category with very few documents).
- **There is no universal "good" threshold.** What is normal depends on the field and the granularity of the categories. Use the reference box plot for context, and the Category Evaluation page (top concepts, most and least relevant documents) to check *why* a category scores as it does.
- **Parents are expected to score higher than their children**, because they pool more diverse documents. Compare categories at the same hierarchy level.

## 6. Caveats

- **Not normalized.** $H$ grows with the number of distinct concepts $K$ (the maximum is $\log_2 K$), and $K$ grows with category size even under the 5,000-document cap. A large category can score higher purely because it has more distinct concepts. Dividing by $\log_2 K$ would give evenness (0 to 1) but would answer a different question, so it is not done here.
- **Not deterministic.** The per-category sample is random, so categories larger than 5,000 documents will give slightly different values on each run.
- **Dependent on the extraction settings.** Thresholds of 0.3 and top-25 are choices; changing them changes the values. Only compare numbers produced with the same settings.
- **Concept extraction is a proxy for topic.** Generic concepts (such as "study" or "analysis") that appear across many documents raise the mass spread, though the relevance threshold reduces this. Synonymous concepts count as distinct, which inflates entropy.
- **Coverage.** Documents absent from the Dimensions publications, grants or patents tables, or with no concepts above the threshold, are silently excluded. A category made mostly of such documents is measured on very little data.
- **Relevance weighting.** A concept's weight is its summed relevance, so a concept present in many documents at modest relevance can outweigh one that is highly relevant in a few.
- **Single-category taxonomies:** the value is computed fine, but there is nothing to compare it against beyond the static reference taxonomies.
