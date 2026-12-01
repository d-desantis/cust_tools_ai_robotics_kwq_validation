# OBJECTIVE

Build a method and pipeline to conduct keyword queries (kwq) in Dimensions that let me test and refine various version to see if I can get better results.

## SKILLS

/python, /sql, /ds-dash, ds-text-embedding

## MCPs and APIs

- Dimensions Semantic Search may be needed
- The Dimensions Knowledge Graph may become useful if the SOLR access becomes problematic

## REFERENCES

`/Users/danieldesantis/ds-projects/onr/cust-analysis-onr-focus-areas-taxonomy/Dan_runs/ONR Queries via Solr.ipynb`
`/Users/danieldesantis/ds-projects/onr/cust-analysis-onr-focus-areas-taxonomy/Dan_runs/Copied 06. Generating ONR Taxonomies.ipynb`
Concept entropy: `./CONCEPT_ENTROPY.md`

## ENVIRONMENT KEYS

All my standard rules apply. You may not READ, PRINT, or DISPLAY the environment values ever. You may read the keys as needed.

The `.env` file contains the following keys for accessing SOLR

```
DIMENSIONS_SOLR_USERNAME
DIMENSIONS_SOLR_PASSWORD
SOLR_CORE_URL_CRED
```

## DESCRIPTIONS AND REQUIREMENTS

- I will be testing various kwq 
  - A test will involve running the query, finding all the resulting publications and patents and determining if the kwq did an adequate job
- This means that I will need to query the SOLR core or Dimensions data and search the text using kwq
  - An example of this exists in two notebooks described in @REFERENCES above
- For now, I envision that I will write a query, that a script can be used to run the query, and then script can return the analysis results that have various testing methods
- For each kwq we test, I'd love to have the entropy, doc type counts, doc counts, concept entropy, etc saved into `data/interim`. The actual data from queries can be saved into `/data/raw`
  - We need good version control and a good way to hold the queries we write so that we can compare them to each other over time
  - Ideally, we'd have a way to look at v1, v2, v3...v_n in a figure showing the change in doc count, the change in entropy, the change in doc types, etc
  - plan a simple validation dashboard for checking the results. It should pull each kwq results and compare them by version
  - I need to be able to reasonably spot check these, so a random sample (say 20% for now but make it variable) that pulls in title and creates a link to the dimensions page in a table or hover text on a 2D map (of the form `https://app.dimensions.ai/details/publication/pub.1123736230`)
- I think a .yaml file kept in a `kwq_test` folder in root is the best way to create the queries and searches
  - We can set a min_year at the year 2000 for default
  - kwq can be a parameter where I fill in the appropriate boolean search terms
  - We should also have search_name parameter and a version parameter to index and tract the results
  - If possible, we should also include some Field of Research level 1 and level 2 parameter to help narrow the search to appropriate items

### Current Validation Methods

- Number of documents and each type (publication or patent)
- Concept Entropy
- cosine similarity
  - We can access embeddings using the /ds-text-embedding skill
- research and suggest some other methods for determin

## OUTPUT

- In chat, questions about the project goal, scope, etc
- Chat discussion about appropriate/acceptable measures of how to determine the quality of the kwq results and if the results are returning appropriately labeled documents
  - As an example, if I search for "Explosives AND Weapon" I need to filter out items that come back about volcanic eruption or plyometric exercise
  - THIS SHOULD HAPPEN BEFORE ANYTHING ELSE. ONLY CREATE THE OTHER OUTPUTS AFTER YOU HAVE DOWN A *WEBSEARCH* and we have discussed the results
- appropriate scripts to access SOLR and run KWQ
- a simple dashboard with methods to validate the results
