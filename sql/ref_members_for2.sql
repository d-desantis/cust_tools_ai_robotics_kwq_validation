-- FoR Level 2 taxonomy
SELECT f.name AS category, pub.id
FROM `dimensions-ai.data_analytics.publications` pub, UNNEST(pub.category_for.second_level.full) f
WHERE f.name IS NOT NULL
