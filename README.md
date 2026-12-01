# KWQ test harness

Write Dimensions keyword queries (kwq) in YAML, run them against SOLR, and compare versions (v1..vn) on document counts,
concept entropy, embedding similarity and hand-labeled precision.

```
kwq_test/<search>.yaml   queries, one entry per version (search_field, first_year/last_year, FoR filters, max_docs)
src/kwq/                 config, solr, enrich (GBQ), metrics, bands, judge (LLM), embed, compare (labels/precision), figures, glossary, references, run
sql/                     all BigQuery queries (.sql)
dashboard/app.py         validation dashboard
data/raw/<search>/<v>/   SOLR hits + the query that produced them
data/interim/<search>/<v>/  metrics.json, docs.parquet (with SOLR score), embeddings, cosine scores, 2D map, judgments.parquet
data/judgments/<search>/ cached LLM-judge scores (shared across versions; keyed by judge_id = model + rubric + prompt)
data/references/         reference taxonomy entropy (Random, FoR L2, OpenAlex L2), computed once at relevance >= 0.5
data/results/            labels.csv (your relevant / not relevant labels) and LLM refinement briefs
```

```bash
# one-time setup: `uv sync` installs src/kwq into .venv (editable), so no PYTHONPATH is needed
# size first (free), then run
uv run python -m kwq.run kwq_test/ai_robotics.yaml --version v1 --count-only
uv run python -m kwq.run kwq_test/ai_robotics.yaml --version v1          # stops if hits > max_docs
uv run python dashboard/app.py                                          # http://127.0.0.1:8050
# label-free precision: kwq.run judges a sample stratified by SOLR-score band with Gemini (needs GEMINI_API_KEY; --skip-judge to skip).
# Judge an already-run version, or your hand-scored docs, without re-running the pipeline:
uv run python -m kwq.judge kwq_test/ai_robotics.yaml --version v3 [--estimate]
uv run python -m kwq.references --taxonomy random for2 openalex2         # one-time, ~$1.8 of BigQuery
```

Key points: entropy uses `concepts_relevant` (relevance >= 0.5) and averages 3 disjoint fixed-seed 5,000-doc samples; kwq sampling is
fixed-seed on purpose (see `src/kwq/metrics.py`), reference sampling uses `RAND()` on purpose (see `sql/ref_entropy.sql`).
A full run scans about 80 GB of BigQuery (about $0.50). Secrets come from `.env` and are never printed.

---

# Customer Analyst Template Repository

This is a template repository designed to promote a consistent project structure within the analyst team. Additional git functionality is used to make it easier to avoid common git mistakes, like uploading large data files.

> [!IMPORTANT]
> Before starting to work in your new repository, review and complete the [Recommended Actions](#recommended-actions) section below.

## Usage

It is easiest to use this repository via the GitHub UI [here](https://github.com/digital-science/cust-analysis-template-repo).

To create a new project, click "Use this template" button in top right corner. From here, select the option to create a new repository. Be sure to select an appropriate name for your repository according to team [naming conventions](https://digital-science.atlassian.net/wiki/spaces/GAT/pages/2929688596/Github+best+practices) (i.e. `cust-analysis-your-project-name`). Once created, you can clone the new repository to your local machine. 

### Structure

This repository is structured so that files of certain types go into specific directories, e.g. Jupyter notebooks (`.ipynb` files) will go into the `notebooks` directory. The overall directory structure looks like:

```
├── data               <- Contains subdirectories where local data files are stored
│   ├── interim        <- Files containing working data that has been transformed
│   ├── results       <- Final, canonical data files for delivery
│   └── input            <- Original, immutable data files, e.g. customer-provided input files
├── figures            <- Generated graphics and figures to be used for reporting
├── notebooks          <- Jupyter notebooks. Using numbered prefixes is a good idea (e.g. "01-exploratory-analysis.ipynb")
├── prompts            <- AI prompts in individual files (.md or .yaml format recommended)
├── sql                <- SQL queries in individual files
├── src                <- Source (python) code for use in this project
├── pyproject.toml     <- Python project configuration file
├── README.md          <- Top-level README for analysts using this project
```

Within these folders are additional `.gitignore` and `desc.txt` files, which provide instructions on which types of files should (not) be tracked in each directory.

> [!IMPORTANT]
> Files that are placed in any of the `data` or `figures` directories are ignored by default. Git is **not** cloud storage, and does not handle large files well. If for some reason you need to include these files in your repository, delete the `.gitignore` file inside these folders. Common data file extensions (such as .json, .xlsx, .gzip, etc) are also ignored by default throughout the project repo. If you need to add a file like this, you can insert an exception into `.gitignore` or force a commit of the file by using the following command:
> ```
> git add -f <file-path>
> ```

### Python project configuration

By default, the repository includes a `pyproject.toml` file which contains project metadata, dependencies and tool configuration. It assumes that [uv](https://docs.astral.sh/uv/) is being used as the default python package and project manager. This is only a suggested initial configuration, and can be changed/deleted if necessary. To create a virtual environment and install dependencies, run:

```
uv sync
```

Some of the dependencies listed in `pyproject.toml` are installed from the Customer Solutions team internal python registry (namely, `ds-analyst-tools` and `ds-dash-support`). This registry requires authentication. Follow the instructions for poetry on [this page](https://docs.ds-analytics.com/technical-team-documentation/team-registry.html) to configure global authentication.

> [!TIP]
> If using [`uv`](https://docs.astral.sh/uv/) for python project management, follow the instructions for uv on [this page](https://docs.ds-analytics.com/technical-team-documentation/team-registry.html) to authenticate, and replace the `[[tool.poetry.source]]` section in `pyproject.toml` with the following:
> ```
> [[tool.uv.index]]
> name = "cust"
> url = "https://us-central1-python.pkg.dev/ds-esd-shared/python/simple"
> ```
