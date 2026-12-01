-- OpenAlex Level 2 taxonomy (documents absent from Dimensions publications drop out at the concepts join)
SELECT lvl.name AS category, o.id
FROM `ds-gov-funder-shared.openalex.pub_to_concepts_display_name` o, UNNEST(o.level_2) lvl
WHERE lvl.name IS NOT NULL
