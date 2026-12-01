-- Concepts per publication from concepts_relevant (pre-filtered to relevance >= 0.5; ~52 GB scan vs ~123 GB for `concepts`).
-- Params: @ids (ARRAY<STRING>), @min_relevance (FLOAT64; keep >= 0.5, lower values return nothing extra)
SELECT
    pub.id,
    c.concept,
    c.relevance
FROM `dimensions-ai.data_analytics.publications` AS pub, UNNEST(pub.concepts_relevant) AS c
WHERE
    pub.id IN UNNEST(@ids)
    AND c.concept IS NOT NULL
    AND c.relevance >= @min_relevance
