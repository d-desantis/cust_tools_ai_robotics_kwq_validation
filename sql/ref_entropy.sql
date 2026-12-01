-- Concept distribution entropy per category, matching CONCEPT_ENTROPY.md:
-- <= {max_docs} docs per category, concepts with relevance >= {min_relevance},
-- top {max_concepts} per doc, probability = summed relevance, entropy in bits.
-- RANDOMNESS NOTE: the per-category sample uses RAND(), so it is NOT reproducible: every execution draws a
-- fresh sample (same as the original taxonomy-validator notebook). This is intentional. These reference
-- values are computed once, saved to data/references/, and reused, so reproducibility is not needed.
-- (kwq runs, by contrast, use a fixed seed; see metrics.py.)
-- The sample MUST be materialized once: RAND() is re-evaluated every time a CTE is referenced, so a CTE used
-- twice would give two different samples (the first version of this query silently did that and was wrong).
CREATE TEMP TABLE sampled AS
WITH members AS (
  {members}
)
SELECT category, id FROM members
QUALIFY ROW_NUMBER() OVER (PARTITION BY category ORDER BY RAND()) <= {max_docs};

WITH doc_concepts AS (
  SELECT pub.id, c.concept, c.relevance
  FROM `dimensions-ai.data_analytics.publications` pub, UNNEST(pub.{concepts_col}) c
  WHERE pub.id IN (SELECT DISTINCT id FROM sampled)
    AND c.concept IS NOT NULL AND c.relevance >= {min_relevance}
  QUALIFY ROW_NUMBER() OVER (PARTITION BY pub.id ORDER BY c.relevance DESC) <= {max_concepts}
),
pooled AS (
  SELECT s.category, d.concept, SUM(d.relevance) AS r
  FROM sampled s JOIN doc_concepts d USING (id)
  GROUP BY 1, 2
),
totals AS (
  SELECT category, SUM(r) AS total, COUNT(*) AS n_concepts FROM pooled GROUP BY 1
)
SELECT
  p.category,
  -SUM((p.r / t.total) * LOG(p.r / t.total, 2)) AS concept_distribution_entropy,
  ANY_VALUE(t.n_concepts) AS n_concepts
FROM pooled p JOIN totals t USING (category)
WHERE p.r > 0
GROUP BY p.category
