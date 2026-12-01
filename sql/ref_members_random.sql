-- Random taxonomy: every publication assigned to one of 20 arbitrary buckets using RAND(), as in the original
-- taxonomy-validator notebook. NOT reproducible by design (computed once and saved to data/references/).
SELECT CAST(1 + CAST(FLOOR(20 * RAND()) AS INT64) AS STRING) AS category, id
FROM `dimensions-ai.data_analytics.publications`
