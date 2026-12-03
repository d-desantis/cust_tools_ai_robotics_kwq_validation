"""One place that defines every metric the dashboard shows. Feeds the hover tooltips (`short`) and the metric dictionary
at the bottom of each tab (`what`, `read`, `caveat`), so the two cannot drift apart.

Keys listed in TAB_METRICS are checked against GLOSSARY when the dashboard starts.
"""

GLOSSARY: dict[str, dict[str, str]] = {
    "documents": {
        "name": "Documents",
        "short": "Number of publications the version returns (after dropping SOLR hits missing from BigQuery and any FoR filter).",
        "what": "Result-set size for the version, stacked by publication type (article, preprint, proceeding, chapter, ...).",
        "read": "Compare against the previous version to see how much a change narrowed or widened the query.",
        "caveat": "Size alone says nothing about quality: a smaller set is better only if it lost mostly irrelevant papers.",
    },
    "jaccard": {
        "name": "Jaccard",
        "short": "Share of documents two versions have in common: shared / (all documents in either). 1 = identical results, 0 = nothing shared.",
        "what": "|A ∩ B| / |A ∪ B| between this version's result IDs and the previous version's.",
        "read": "High = the result set barely moved; low = it changed a lot. It tells you HOW MUCH changed, not whether the change was good.",
        "caveat": "When a version is a strict subset of the last (e.g. v3 = v2 minus chapters and books) Jaccard is just |v3| / |v2|, so a big deliberate cut can still score high. Look at added vs dropped counts and at precision.",
    },
    "added_dropped": {
        "name": "Added / dropped",
        "short": "Documents in this version but not the previous one (added), and in the previous one but not this one (dropped).",
        "what": "The two set differences behind Jaccard, as counts.",
        "read": "Dropped docs are what your edit removed; added docs are what it let in. Check a few of each against your rubric.",
        "caveat": "Counts are of documents, not of relevant documents; most of a drop may be noise, which is the point of tightening.",
    },
    "entropy": {
        "name": "Concept entropy",
        "short": "Shannon entropy (bits) of the concepts across the result set: higher = more varied topics, lower = more focused.",
        "what": "Entropy of pooled concept relevance (concepts_relevant >= 0.5, top 25 per doc) over fixed-seed samples of up to 5,000 docs. Shown as the mean of 3 disjoint replicates; the bar is min to max.",
        "read": "A focused topic sits below the Random reference. A version that wanders into other fields rises toward it.",
        "caveat": "Entropy also rises with the number of distinct concepts, so a small result set can look focused partly because of its size. Reference lines were computed with identical settings.",
    },
    "entropy_reference": {
        "name": "Reference entropy lines",
        "short": "Median entropy of categories in a reference taxonomy (band = 5th to 95th percentile). Toggle them with the chips.",
        "what": "Random (Dimensions overall), FoR level 2 and OpenAlex level 2, each computed once with the same settings as kwq runs.",
        "read": "Random is the ceiling (no topical focus); FoR and OpenAlex show how focused established categories are.",
        "caveat": "Reference categories are much larger or smaller than a kwq result set, so compare levels loosely, not to the second decimal.",
    },
    "cos_centroid": {
        "name": "Cosine to centroid",
        "short": "Mean cosine similarity of each embedded doc to the average embedding of its own version. Higher = a tighter, more uniform result set.",
        "what": "Embeddings (title + abstract) of a fixed-seed sample of up to 5,000 docs, compared with that sample's centroid.",
        "read": "Tightness only. It rises when a version gets more homogeneous.",
        "caveat": "A tight set can be uniformly OFF-topic, and each version has its own centroid. It is not a relevance score.",
    },
    "cos_def": {
        "name": "Cosine to definition",
        "short": "Mean cosine similarity to the closest of the topic-definition anchors in the YAML. Higher = closer to the topic as you described it.",
        "what": "The embedding of each doc against the embedding_topic_definition anchors (best anchor per doc).",
        "read": "A rising mean and 5th percentile suggest the version is more on-topic.",
        "caveat": "Depends on how the anchors are worded. The AUC card on the Precision tab shows whether it actually tracks your scores.",
    },
    "cos_hyde": {
        "name": "Cosine to HyDE centroid",
        "short": "Cosine similarity of each doc to one topic centroid: the average embedding of Gemini-written hypothetical abstracts expanded from each topic-definition anchor.",
        "what": "Per doc, cosine to the unit-mean embedding of ~5 generated abstracts per anchor (cached in data/interim/<search>/hyde.parquet).",
        "read": "Use it next to 'cosine to definition': the centroid blends the anchors into one topic, the anchor score keeps each sub-topic sharp.",
        "caveat": "The abstracts reflect Gemini's view of the topic, and Gemini is also the judge. Trust it only if its AUC on the Precision tab beats the other two.",
    },
    "cos_def_p05": {
        "name": "Cosine to definition, 5th percentile",
        "short": "The cosine below which the worst 5% of docs fall. Low = a tail of off-topic papers.",
        "what": "5th percentile of cosine to definition.",
        "read": "Watch it alongside the mean: a version can keep the mean and still carry a bad tail.",
        "caveat": "Based on the embedded sample, not every result.",
    },
    "centroid_drift": {
        "name": "Centroid cosine vs previous",
        "short": "Cosine between this version's centroid and the previous version's. 1 = same centre of mass.",
        "what": "How far the 'average paper' moved between versions.",
        "read": "Near 1 = same topic mix; lower = the version shifted toward different material.",
        "caveat": "Averages hide changes in the tails.",
    },
    "year_mix": {
        "name": "Documents by year",
        "short": "Number of documents per publication year, per version.",
        "what": "Year distribution of each result set.",
        "read": "Shows whether a change affected old or recent papers; AI and robotics queries usually grow steeply.",
        "caveat": "Counts follow the field's growth, not just the query.",
    },
    "for_mix": {
        "name": "Field of Research (level 1)",
        "short": "Share of documents in each Field of Research (level 1 category), top 10.",
        "what": "FoR level 1 mix of each version (a doc can sit in several fields).",
        "read": "Unexpected fields (e.g. biomedical for a robotics query) point to leakage through generic keywords.",
        "caveat": "FoR is assigned automatically and is coarse.",
    },
    "not_in_gbq": {
        "name": "Not in BigQuery",
        "short": "SOLR hits with no row in the BigQuery publications view (index lag). They are dropped.",
        "what": "n_not_in_gbq in the metrics table.",
        "read": "Should be tiny (v3: 390 of 128,467).",
        "caveat": "A large value means SOLR and BigQuery are out of sync, so counts may be off.",
    },
    "solr_band": {
        "name": "SOLR-score band",
        "short": "Results sorted by SOLR score and cut into 5 equal-size groups: band 1 = top-scoring 20%, band 5 = lowest 20%.",
        "what": "SOLR's own match score for each hit (term frequency, how many OR clauses fired). Bands are quantiles within each version, so they compare across versions.",
        "read": "Shows where noise sits: noisy band 1 = the core terms attract off-topic papers; noisy band 5 = a long tail of weak matches.",
        "caveat": "The score measures how strongly the TEXT matched, not topical fit (rank correlation with your v3 scores was about 0.57 on 29 docs).",
    },
    "judge_precision": {
        "name": "Judge precision",
        "short": "Share of results an LLM judge scores 4-5, among its 4-5 and 1-2 calls (3s left out). Sampled across SOLR-score bands. Needs no hand labels.",
        "what": "Gemini scores a sample (default 25 docs per band) on your 1-5 rubric from title + abstract; overall precision is the band-size-weighted mean, with a 95% interval.",
        "read": "A label-free estimate for every run. Compare versions on it, and compare it with your own precision on the Precision tab.",
        "caveat": "The judge is not you: until it agrees with your scores (see Judge vs human) treat it as uncalibrated. With 125 docs the interval is about +/-9 points. It is a precision number only: a version can score higher simply by returning fewer, safer papers.",
    },
    "judge_band_precision": {
        "name": "Judge precision by band",
        "short": "The judge's precision inside each SOLR-score band, per version.",
        "what": "Precision per band with Wilson intervals; bars are grouped by version.",
        "read": "A drop from band 1 to band 5 is expected. Low precision in band 1 means the core terms are noisy; a flat line means SOLR score does not separate good from bad here.",
        "caveat": "About 25 docs per band: intervals are roughly +/-20 points, so do not over-read one band.",
    },
    "score": {
        "name": "Score (1-5)",
        "short": "Your relevance score: 5 clearly relevant ... 1 unrelated. Blank = unanswered. 4-5 count as relevant, 1-2 as not relevant, 3 is borderline.",
        "what": "Typed into the table; saved at once to data/results/labels.csv.",
        "read": "See the Scoring rubric above the table.",
        "caveat": "A doc keeps one score across versions (latest wins).",
    },
    "selection_type": {
        "name": "Selection type",
        "short": "How a doc got into the sample: random, closest to the centroid, or farthest from it. Hidden while you score.",
        "what": "Random docs drive precision; closest and farthest are picked for spread.",
        "read": "If distance from the centroid tracks relevance you expect closest > random > farthest in mean score.",
        "caveat": "Closest and farthest are not random, so they are left out of precision.",
    },
    "doc_type": {
        "name": "Doc type",
        "short": "Publication type: article, preprint, proceeding, chapter, book, monograph, seminar.",
        "what": "SOLR's pub_class for the doc.",
        "read": "Use it to test hunches such as 'proceedings are unreliable'.",
        "caveat": "Few scored docs per type per round, so read n before concluding.",
    },
    "umap_map": {
        "name": "Embedding map",
        "short": "2D layout of the embedded docs (UMAP): nearby points have similar text. Large points are the spot-check docs.",
        "what": "UMAP of the title + abstract embeddings; coordinates are cached per version.",
        "read": "Look for isolated islands of off-topic docs. Click a point for its title and link.",
        "caveat": "Distances in a 2D projection are approximate; clusters are suggestive, not exact.",
    },
    "human_precision": {
        "name": "Precision (your scores)",
        "short": "Relevant (4-5) divided by relevant + not relevant (1-2) among your scored RANDOM docs for each version. Bar = 95% Wilson interval.",
        "what": "The headline quality number from your hand scores.",
        "read": "With about 20 docs the interval is wide (roughly +/-20 points): treat differences under that as noise.",
        "caveat": "Excludes borderline (3) and the closest/farthest docs. It measures precision only, not whether relevant papers were lost (recall is not measured).",
    },
    "mean_score": {
        "name": "Mean score",
        "short": "Average of your 1-5 scores, including 3s.",
        "what": "A smoother companion to precision that uses every scored doc.",
        "read": "Moves with quality even when few docs cross the 4 or 2 cut-offs.",
        "caveat": "Treats the 1-5 scale as evenly spaced.",
    },
    "doc_type_scores": {
        "name": "Mean score by document type",
        "short": "Your average score for each publication type, random docs, all versions pooled.",
        "what": "Tests whether one document type is dragging precision down.",
        "read": "Read n_scored first.",
        "caveat": "Small counts per type.",
    },
    "auc": {
        "name": "AUC (cosine vs your scores)",
        "short": "Chance that a doc you scored 1-2 has a lower cosine than one you scored 4-5. 0.5 = no signal, 1.0 = perfect.",
        "what": "Checks whether the embedding scores can stand in for hand scoring.",
        "read": "Above about 0.7 the cosine is a usable warning signal; near 0.5 ignore it.",
        "caveat": "Needs at least 3 docs in each group.",
    },
    "judge_vs_human": {
        "name": "Judge vs human",
        "short": "How closely the LLM judge's scores match yours on docs both scored.",
        "what": "On docs you scored: Spearman rank correlation, agreement on relevant vs not relevant (3s left out), and share within 1 point.",
        "read": "High agreement means the judge's label-free precision can be trusted for that topic; below about 20 shared docs it is shown as uncalibrated.",
        "caveat": "Your hand-scored docs are judged on the next run, or at once with: uv run python -m kwq.judge kwq_test/<search>.yaml",
    },
    "export_brief": {
        "name": "LLM refinement brief",
        "short": "A markdown summary of the query, precision and your scored false/true positives, for refining the next query.",
        "what": "Same content the refine-kwq skill reads.",
        "read": "Paste it into an LLM, or call /refine-kwq.",
        "caveat": "Only titles are stored locally, so term matches are heuristic.",
    },
}

TAB_METRICS: dict[str, list[str]] = {
    "compare": ["documents", "added_dropped", "jaccard", "entropy", "entropy_reference", "cos_centroid", "cos_def", "cos_def_p05", "cos_hyde",
                "centroid_drift", "year_mix", "for_mix", "not_in_gbq", "solr_band", "judge_precision", "judge_band_precision"],
    "spot": ["score", "selection_type", "doc_type", "cos_def", "cos_hyde", "cos_centroid", "umap_map"],
    "prec": ["human_precision", "mean_score", "doc_type_scores", "auc", "judge_precision", "judge_vs_human", "export_brief"],
}


def check() -> None:
    """Fail fast if a tab references a metric that has no definition."""
    missing = sorted({k for keys in TAB_METRICS.values() for k in keys} - set(GLOSSARY))
    if missing:
        raise KeyError(f"TAB_METRICS refers to undefined glossary keys: {missing}")


def dictionary_markdown(tab: str) -> str:
    return "\n\n".join(f"**{GLOSSARY[k]['name']}**  \n{GLOSSARY[k]['what']}  \n*How to read it:* {GLOSSARY[k]['read']}  \n"
                       f"*Caveat:* {GLOSSARY[k]['caveat']}" for k in TAB_METRICS[tab])
