-- Publication metadata for a list of ids. Param: @ids (ARRAY<STRING>)
SELECT
  pub.id,
  pub.title.preferred AS title,
  pub.year AS pub_year,
  ARRAY(SELECT f.name FROM UNNEST(pub.category_for.first_level.full) f) AS for_level1,
  ARRAY(SELECT f.name FROM UNNEST(pub.category_for.second_level.full) f) AS for_level2
FROM `dimensions-ai.data_analytics.publications` pub
WHERE pub.id IN UNNEST(@ids)
