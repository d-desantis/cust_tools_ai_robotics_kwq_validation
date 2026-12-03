"""KWQ validation dashboard.  Run:  uv run python dashboard/app.py   (http://127.0.0.1:8050)

Reads only local files written by kwq.run (no BigQuery here), so the GBQ DashDataManager from the ds-dash skill is not used.
UI conventions follow the ds-dash skill: Mantine components, ds_dash_support styling/palettes, Plotly, empty-data guards.

Tabs: Compare versions | Spot-check & label | Precision & export
RANDOMNESS NOTE: the spot-check sample is fixed-seed per search/version (see compare.py) so it does not reshuffle
while you label.
"""
import sys
from pathlib import Path

# Make `kwq` importable without setting PYTHONPATH (the package lives in ../src). Run from the project root so the
# relative paths (data/, kwq_test/) resolve.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import dash  # noqa: E402
import dash_mantine_components as dmc  # noqa: E402
import pandas as pd  # noqa: E402
import ds_dash_support as ds  # noqa: E402
from dash import Input, Output, State, callback, dash_table, dcc, html  # noqa: E402
from ds_dash_support.themes.looker import Container  # noqa: E402

from kwq import compare as cmp  # noqa: E402
from kwq import figures as fg  # noqa: E402
from kwq import glossary as gl  # noqa: E402
from kwq.config import load_search  # noqa: E402

app = dash.Dash(__name__, title="KWQ validation", suppress_callback_exceptions=True, external_stylesheets=[ds.STYLES],
                meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}])

REFS = ["Random (Dimensions Overall)", "FoR (Lvl. 2)", "OpenAlex (Lvl. 2)"]


def card(children, **kw):
    return dmc.Card(children, withBorder=True, radius="md", p="md", **kw)


gl.check()  # every metric a tab refers to must be defined in glossary.py


def info(key: str):
    """Small badge with the metric's name; hovering shows its one-line definition (glossary.py is the single source)."""
    g = gl.GLOSSARY[key]
    return dmc.Tooltip(label=g["short"], multiline=True, w=340, withArrow=True, position="top-start", children=dmc.Badge(
        f"{g['name']} ⓘ", variant="light", color="gray", style={"cursor": "help", "textTransform": "none"}))


def metric_row(*keys: str):
    return dmc.Group([info(k) for k in keys], gap=6, mb="xs")


def chart_card(child, *keys: str):
    return card([metric_row(*keys), child])


def dictionary(tab: str):
    return dmc.Accordion(variant="contained", mt="md", children=[dmc.AccordionItem(value="dictionary", children=[
        dmc.AccordionControl("Metric dictionary: what each number on this page means"),
        dmc.AccordionPanel(dcc.Markdown(gl.dictionary_markdown(tab), style={"fontSize": 13}))])])


# --------------------------------------------------------------------------------------------- layout
controls = card(dmc.Group([
    dmc.Select(id="search-select", label="Search", data=[], w=220, allowDeselect=False),
    dmc.Select(id="version-select", label="Version (spot-check, precision)", data=[], w=230, allowDeselect=False),
    dmc.Stack([dmc.Text("Sample fraction of embedded docs", size="sm", fw=500),
               dmc.Slider(id="frac", min=0.01, max=1, step=0.01, value=cmp.DEFAULT_FRAC, w=240,
                          marks=[{"value": 0.2, "label": "20%"}, {"value": 0.5, "label": "50%"}, {"value": 1, "label": "100%"}])], gap=2),
    dmc.NumberInput(id="max-n", label="N random docs", value=cmp.DEFAULT_MAX_N, min=5, max=5000, step=5, w=120),
    dmc.NumberInput(id="n-closest", label="Closest to centroid", value=cmp.DEFAULT_N_CLOSEST, min=0, max=50, step=1, w=140),
    dmc.NumberInput(id="n-farthest", label="Farthest from centroid", value=cmp.DEFAULT_N_FARTHEST, min=0, max=50, step=1, w=150),
    dmc.Button("Reload data", id="reload", variant="light", mt=24),
], align="flex-start", gap="lg"))

tab_compare = dmc.Stack([
    card([dmc.Text("Reference entropy lines (toggle)", fw=500, size="sm"),
          dmc.ChipGroup(id="ref-chips", multiple=True, value=REFS, children=[dmc.Chip(r, value=r) for r in REFS]),
          dmc.Text("References are the median entropy of categories in each taxonomy (band: 5th to 95th percentile), "
                   "computed once with the same settings as kwq runs. Entropy rises with the number of distinct concepts, "
                   "so a small result set can sit below a reference partly because of size.", size="xs", c="dimmed")]),
    dmc.SimpleGrid(cols={"base": 1, "lg": 2}, children=[
        chart_card(dcc.Graph(id="g-entropy"), "entropy", "entropy_reference"), chart_card(dcc.Graph(id="g-counts"), "documents"),
        chart_card(dcc.Graph(id="g-judge"), "judge_precision"), chart_card(dcc.Graph(id="g-bands"), "solr_band", "judge_band_precision"),
        chart_card(dcc.Graph(id="g-cosine"), "cos_centroid", "cos_def", "cos_def_p05", "cos_hyde"), chart_card(dcc.Graph(id="g-overlap"), "jaccard", "added_dropped"),
        chart_card(dcc.Graph(id="g-year"), "year_mix"), chart_card(dcc.Graph(id="g-for"), "for_mix")]),
    card([dmc.Text("All metrics", fw=500), metric_row("centroid_drift", "not_in_gbq"),
          dash_table.DataTable(id="metrics-table", page_size=12, style_table={"overflowX": "auto"}, style_cell={"fontSize": 12, "padding": "4px 8px"})]),
    dictionary("compare"),
], gap="md")

tab_spot = dmc.Stack([
    dmc.Accordion(value="rubric", variant="contained", children=[dmc.AccordionItem(value="rubric", children=[
        dmc.AccordionControl("Scoring rubric (what 1-5 mean)"),
        dmc.AccordionPanel(dcc.Markdown(id="rubric-body", style={"fontSize": 13}))])]),
    metric_row("score", "selection_type", "doc_type", "cos_def", "cos_hyde", "cos_centroid", "umap_map"),
    dmc.Group([dmc.Text("Color map by", size="sm", fw=500),
               dmc.SegmentedControl(id="color-by", value="label", data=[
                   {"label": "your score (blind)", "value": "label"},
                   {"label": "selection type", "value": "selection_type"},
                   {"label": "cosine to definition", "value": "cos_to_definition"},
                   {"label": "cosine to HyDE centroid", "value": "cos_to_hyde_centroid"},
                   {"label": "cosine to centroid", "value": "cosine_to_centroid"}]),
               dmc.Switch(id="show-clusters", label="Label outlying clusters", checked=False),
               dmc.Text("Cosine columns, the Selection type column and the matching hover values are hidden while you score, so "
                        "they cannot bias you. Use 'Toggle Columns' on the table to show them afterwards. Cluster labels are also derived from the cosine "
                        "to the centroid, so the switch starts off.", size="xs", c="dimmed")]),
    dmc.SimpleGrid(cols={"base": 1, "xl": 2}, children=[
        card([dmc.Text(id="sample-caption", size="sm", c="dimmed", mb="xs"),
              dmc.Text(id="score-warning", size="sm", c="red", mb="xs"),
              dash_table.DataTable(
                  id="sample-table", page_size=15, editable=True, sort_action="native", filter_action="native",
                  columns=[{"name": "Title", "id": "title", "editable": False}, {"name": "Year", "id": "pub_year", "editable": False},
                           {"name": "Doc type", "id": "pub_class", "editable": False},  # visible by default (article, proceeding, ...)
                           {"name": "Link", "id": "link", "presentation": "markdown", "editable": False},
                           {"name": "Score 1-5 (type a number; blank = unanswered)", "id": "score", "type": "numeric",
                            "on_change": {"action": "coerce", "failure": "reject"}, "validation": {"allow_null": True}},
                           {"name": "Note (editable)", "id": "note", "type": "text"},
                           {"name": "Selection type", "id": "selection_type", "editable": False},
                           {"name": "Cos def", "id": "cos_def", "editable": False}, {"name": "Cos HyDE", "id": "cos_hyde", "editable": False}, {"name": "Cos centroid", "id": "cos_centroid", "editable": False}],
                  hidden_columns=["selection_type", "cos_def", "cos_hyde", "cos_centroid"],  # hidden = blind scoring (Doc type is shown)
                  markdown_options={"link_target": "_blank"},
                  style_cell={"fontSize": 12, "padding": "4px 8px", "whiteSpace": "normal", "height": "auto", "textAlign": "left"},
                  style_cell_conditional=[{"if": {"column_id": "title"}, "minWidth": "280px", "width": "340px"},
                                          {"if": {"column_id": "score"}, "width": "130px", "fontWeight": "600", "textAlign": "center"}],
                  style_header={"whiteSpace": "normal", "height": "auto"},
                  style_data_conditional=[  # equality tests only, so blank (null) cells are never colored
                      *[{"if": {"filter_query": f"{{score}} = {k}"}, "backgroundColor": "#e6f4ee"} for k in (4, 5)],
                      {"if": {"filter_query": "{score} = 3"}, "backgroundColor": "#fdf0e3"},
                      *[{"if": {"filter_query": f"{{score}} = {k}"}, "backgroundColor": "#f8e5e3"} for k in (1, 2)]],
                  style_table={"overflowX": "auto"})]),
        card([dcc.Graph(id="g-map"), dmc.Paper(id="map-detail", p="sm", withBorder=True,
                                               children=dmc.Text("Click any point to see its title, pub id and Dimensions link.", size="sm", c="dimmed"))])]),
    dictionary("spot"),
], gap="md")

tab_prec = dmc.Stack([
    dmc.SimpleGrid(cols={"base": 1, "lg": 2}, children=[
        chart_card(dcc.Graph(id="g-precision"), "human_precision"),
        card([dmc.Text("Precision table", fw=500), metric_row("human_precision", "mean_score"), dash_table.DataTable(id="prec-table", style_cell={"fontSize": 12, "padding": "4px 8px"}),
              dmc.Text("Precision = relevant (score 4-5) / (relevant + not relevant (1-2)) among scored docs in each version's own sample. "
                       "Score 3 is excluded from precision; mean_score includes every scored doc. "
                       "Scores carry across versions, but only docs in a version's sample count for it.",
                       size="xs", c="dimmed", mt="xs")])]),
    card([dmc.Text("Judge vs your scores", fw=500), metric_row("judge_vs_human", "judge_precision"),
          dmc.Text(id="judge-agree-caption", size="xs", c="dimmed", mb="xs"), html.Div(id="judge-agree")]),
    card([dmc.Text("Mean score by selection type (descriptive, not precision)", fw=500), metric_row("selection_type"),
          dmc.Text("If distance from the centroid tracks relevance you expect closest > random > farthest. The closest and farthest docs "
                   "are picked, not random, so they are left out of the precision estimate above.", size="xs", c="dimmed", mb="xs"),
          dash_table.DataTable(id="strata-table", style_cell={"fontSize": 12, "padding": "4px 8px"})]),
    card([dmc.Text("Mean score by document type (random docs, all versions pooled)", fw=500), metric_row("doc_type_scores"),
          dmc.Text("Tests hunches such as 'conference proceedings are unreliable'. Read n_scored first: with 20 labels per round the "
                   "counts per type are small. The 'Doc type' column is shown in the spot-check table.", size="xs", c="dimmed", mb="xs"),
          dash_table.DataTable(id="class-table", style_cell={"fontSize": 12, "padding": "4px 8px"})]),
    card([dmc.Text("Do the cosine scores predict irrelevance? (selected version, docs scored 1-2 vs 4-5)", fw=500), metric_row("auc"),
          dmc.Text("AUC: chance a not-relevant doc has a lower cosine than a relevant one. 0.5 = no signal, 1.0 = perfect.", size="xs", c="dimmed", mb="xs"),
          html.Div(id="auc-cards")]),
    card([dmc.Group([dmc.Button("Export brief for LLM query refinement", id="export-btn"), dmc.Text(id="export-msg", size="sm"), info("export_brief")]),
          dcc.Markdown(id="export-preview", style={"maxHeight": 360, "overflowY": "auto", "fontSize": 13, "marginTop": 8})]),
    dictionary("prec"),
], gap="md")

app.layout = ds.DimensionsDashboardManager(id="dashboard-manager", children=[dmc.MantineProvider([Container([
    dmc.Title("KWQ validation dashboard", order=2, mb="xs"),
    dmc.Text("Compare keyword-query versions, spot-check results, and track estimated precision.", c="dimmed", mb="md"),
    controls,
    dmc.Tabs(value="compare", mt="md", children=[
        dmc.TabsList([dmc.TabsTab("Compare versions", value="compare"), dmc.TabsTab("Spot-check & label", value="spot"),
                      dmc.TabsTab("Precision & export", value="prec")]),
        dmc.TabsPanel(tab_compare, value="compare", pt="md"), dmc.TabsPanel(tab_spot, value="spot", pt="md"),
        dmc.TabsPanel(tab_prec, value="prec", pt="md")]),
    dcc.Store(id="label-tick", data=0),
])])])


# --------------------------------------------------------------------------------------------- callbacks
@callback(Output("search-select", "data"), Output("search-select", "value"), Input("reload", "n_clicks"), State("search-select", "value"))
def load_searches(_, current):
    s = cmp.list_searches()
    return s, (current if current in s else (s[0] if s else None))


@callback(Output("version-select", "data"), Output("version-select", "value"), Input("search-select", "value"), Input("reload", "n_clicks"),
          State("version-select", "value"))
def load_versions(search, _, current):
    v = cmp.list_versions(search) if search else []
    return v, (current if current in v else (v[-1] if v else None))


@callback(Output("g-entropy", "figure"), Output("g-counts", "figure"), Output("g-cosine", "figure"), Output("g-overlap", "figure"),
          Output("g-year", "figure"), Output("g-for", "figure"), Output("metrics-table", "data"), Output("metrics-table", "columns"),
          Output("g-judge", "figure"), Output("g-bands", "figure"),
          Input("search-select", "value"), Input("ref-chips", "value"), Input("reload", "n_clicks"))
def update_compare(search, refs, _):
    if not search:
        e = fg.empty_figure("No searches found. Run kwq.run first.")
        return e, e, e, e, e, e, [], [], e, e
    m = cmp.load_metrics(search)
    bands = cmp.reference_bands()
    t = m.round(3)
    return (fg.fig_entropy(m, bands, refs or []), fg.fig_counts_by_class(cmp.load_distribution(search, "n_by_pub_class"), m), fg.fig_cosine(m), fg.fig_overlap(m),
            fg.fig_year(cmp.load_distribution(search, "n_by_year")), fg.fig_for(cmp.load_distribution(search, "for_level1")),
            t.to_dict("records"), [{"name": c, "id": c} for c in t.columns],
            fg.fig_judge_precision(m), fg.fig_band_precision(cmp.load_judge_bands(search)))


def _sel(n_closest, n_farthest):
    """Header inputs -> (n_closest, n_farthest); None / blank falls back to the defaults, 0 is allowed."""
    return (cmp.DEFAULT_N_CLOSEST if n_closest is None else int(n_closest),
            cmp.DEFAULT_N_FARTHEST if n_farthest is None else int(n_farthest))


@callback(Output("sample-table", "data"), Output("sample-caption", "children"),
          Input("search-select", "value"), Input("version-select", "value"), Input("frac", "value"), Input("max-n", "value"),
          Input("n-closest", "value"), Input("n-farthest", "value"), Input("reload", "n_clicks"))
def update_table(search, version, frac, max_n, n_closest, n_farthest, _):
    if not (search and version):
        return [], "Nothing to show yet."
    s = cmp.spot_check_sample(search, version, frac or cmp.DEFAULT_FRAC, max_n, *_sel(n_closest, n_farthest))
    s["link"] = ["[open](" + u + ")" for u in s["url"]]
    s["cos_def"] = s.get("cos_to_definition", float("nan")).round(3)
    s["cos_hyde"] = s.get("cos_to_hyde_centroid", float("nan")).round(3)
    s["cos_centroid"] = s.get("cosine_to_centroid", float("nan")).round(3)
    s["score"] = [None if pd.isna(x) else int(x) for x in s["score"]]  # None = unanswered (blank cell)
    if "pub_class" not in s:  # older outputs written before document type was recorded
        s["pub_class"] = None
    s["selection_type"] = s["selection_type"].map({"random": "random", "closest": "closest to centroid", "farthest": "farthest from centroid"})
    cols = ["id", "doc_type", "title", "pub_year", "link", "score", "note", "selection_type", "pub_class", "cos_def", "cos_hyde", "cos_centroid"]
    counts = s["selection_type"].value_counts()
    mix = " + ".join(f"{counts.get(k, 0)} {k}" for k in ("random", "closest to centroid", "farthest from centroid"))
    return s[cols].to_dict("records"), f"{len(s)} docs ({mix}), shuffled; fixed seed for {search}/{version}; {sum(x is not None for x in s['score'])} already scored."


@callback(Output("rubric-body", "children"), Input("search-select", "value"))
def update_rubric(search):
    try:
        s = load_search(f"kwq_test/{search}.yaml")
    except (FileNotFoundError, TypeError):
        return "_No rubric found (kwq_test/<search>.yaml)._"
    return f"**Definition.** {' '.join(s.relevance_definition.split())}\n\n**Scores.** {' '.join((s.scoring_guide or 'No scoring_guide in the YAML.').split())}"


@callback(Output("label-tick", "data"), Output("sample-table", "data", allow_duplicate=True), Output("score-warning", "children"),
          Input("sample-table", "data_timestamp"), State("sample-table", "data"), State("sample-table", "data_previous"),
          State("search-select", "value"), State("version-select", "value"), State("label-tick", "data"), prevent_initial_call=True)
def save_edits(_, data, previous, search, version, tick):
    """Save changed scores/notes. A score that is not a whole number 1-5 (or blank) is rejected and the cell reverts."""
    prev = {r["id"]: r for r in (previous or [])}
    rejected, fixed = [], [dict(r) for r in (data or [])]
    for r in fixed:
        p = prev.get(r["id"])
        if p is None:
            continue
        try:
            new_score = cmp.parse_score(r.get("score"))
        except ValueError:
            rejected.append(r.get("score"))
            r["score"] = p.get("score")  # revert the cell to what it was
            continue
        try:
            old_score = cmp.parse_score(p.get("score"))
        except ValueError:  # previous cell state was itself a rejected entry; treat as blank
            old_score = None
        if new_score != old_score or (r.get("note") or "") != (p.get("note") or ""):
            cmp.save_label(search, version, r["id"], r["doc_type"], new_score, r.get("note") or "")
            r["score"] = new_score
    warning = f"Rejected {len(rejected)} entr{'y' if len(rejected) == 1 else 'ies'} ({', '.join(map(str, rejected))}): scores must be whole numbers {cmp.SCORE_MIN}-{cmp.SCORE_MAX}. Previous values kept." if rejected else ""
    return (tick or 0) + 1, (fixed if rejected else dash.no_update), warning


@callback(Output("g-map", "figure"), Input("search-select", "value"), Input("version-select", "value"), Input("frac", "value"), Input("max-n", "value"),
          Input("n-closest", "value"), Input("n-farthest", "value"), Input("color-by", "value"), Input("show-clusters", "checked"), Input("label-tick", "data"), Input("reload", "n_clicks"))
def update_map(search, version, frac, max_n, n_closest, n_farthest, color_by, show_clusters, _tick, _):
    if not (search and version):
        return fg.empty_figure()
    try:
        xy = cmp.map_points(search, version)
    except FileNotFoundError:
        return fg.empty_figure("No embeddings for this version (run without --skip-embed).")
    clusters = cmp.cluster_labels(search, version) if show_clusters else None
    return fg.fig_map(cmp.spot_check_sample(search, version, frac or cmp.DEFAULT_FRAC, max_n, *_sel(n_closest, n_farthest)), xy, color_by, clusters)


@callback(Output("map-detail", "children"), Input("g-map", "clickData"))
def show_point(click):
    if not click or not click["points"] or click["points"][0].get("customdata") is None:
        return dmc.Text("Click any point to see its title, pub id and Dimensions link.", size="sm", c="dimmed")
    _id, url, title = click["points"][0]["customdata"]
    return dmc.Stack([dmc.Text(title, fw=500, size="sm"), dmc.Text(_id, size="xs", c="dimmed"), dmc.Anchor(url, href=url, target="_blank", size="sm")], gap=2)


@callback(Output("g-precision", "figure"), Output("prec-table", "data"), Output("prec-table", "columns"), Output("auc-cards", "children"),
          Output("strata-table", "data"), Output("strata-table", "columns"), Output("class-table", "data"), Output("class-table", "columns"),
          Input("search-select", "value"), Input("version-select", "value"), Input("frac", "value"), Input("max-n", "value"),
          Input("n-closest", "value"), Input("n-farthest", "value"), Input("label-tick", "data"), Input("reload", "n_clicks"))
def update_precision(search, version, frac, max_n, n_closest, n_farthest, _tick, _):
    if not search:
        return fg.empty_figure(), [], [], None, [], [], [], []
    nc, nf, fr = *_sel(n_closest, n_farthest), frac or cmp.DEFAULT_FRAC
    p = cmp.precision_table(search, fr, max_n, nc, nf)
    t = p.round(3)
    st = cmp.strata_table(search, fr, max_n, nc, nf).round(2)
    ct = cmp.class_table(search, fr, max_n, nc, nf).round(2)
    cards = dmc.Text("Select a version.", size="sm", c="dimmed")
    if version:
        s = cmp.spot_check_sample(search, version, fr, max_n, nc, nf)
        fmt = lambda x: "needs 3+ scored docs of each kind" if x is None else f"{x:.2f}"

        def row(title, note, a):
            return dmc.Stack([dmc.Text(title, fw=500, size="sm"), dmc.Text(note, size="xs", c="dimmed"), dmc.SimpleGrid(cols=4, children=[
                card([dmc.Text("Cosine to definition", size="xs", c="dimmed"), dmc.Title(fmt(a["cos_to_definition"]), order=3)]),
                card([dmc.Text("Cosine to HyDE centroid", size="xs", c="dimmed"), dmc.Title(fmt(a.get("cos_to_hyde_centroid")), order=3)]),
                card([dmc.Text("Cosine to centroid", size="xs", c="dimmed"), dmc.Title(fmt(a["cosine_to_centroid"]), order=3)]),
                card([dmc.Text("Scored docs (4-5 vs 1-2)", size="xs", c="dimmed"), dmc.Title(f"{a['n_relevant']} relevant / {a['n_not_relevant']} not", order=4)])])], gap=4)

        cards = dmc.Stack([
            row("Random docs only (unbiased)", "Use this one to judge whether the cosines predict relevance.", cmp.proxy_auc(s[s["selection_type"] == "random"])),
            row("All docs including closest/farthest (optimistic)", "More labels, but the farthest/closest were picked for being extreme, which inflates the AUC for cosine to centroid.", cmp.proxy_auc(s))], gap="md")
    return (fg.fig_precision(p), t.to_dict("records"), [{"name": c, "id": c} for c in t.columns], cards,
            st.to_dict("records"), [{"name": c, "id": c} for c in st.columns], ct.to_dict("records"), [{"name": c, "id": c} for c in ct.columns])


@callback(Output("judge-agree", "children"), Output("judge-agree-caption", "children"),
          Input("search-select", "value"), Input("label-tick", "data"), Input("reload", "n_clicks"))
def update_agreement(search, _tick, _):
    if not search:
        return dmc.Text("Select a search.", size="sm", c="dimmed"), ""
    a = cmp.judge_vs_human(search)
    if a["status"] == "none":
        return (dmc.Text("No doc has both a hand score and a judge score yet. Run kwq.run (judges your scored docs too) or "
                         "uv run python -m kwq.judge kwq_test/<search>.yaml", size="sm", c="dimmed"), "")
    pct = lambda x: "n/a" if x is None else f"{x:.0%}"
    sp = "n/a" if a["spearman"] is None else f"{a['spearman']:.2f}"
    tiles = dmc.SimpleGrid(cols=4, children=[
        card([dmc.Text("Docs scored by both", size="xs", c="dimmed"), dmc.Title(str(a["n"]), order=3)]),
        card([dmc.Text("Rank correlation (Spearman)", size="xs", c="dimmed"), dmc.Title(sp, order=3)]),
        card([dmc.Text(f"Same call, relevant vs not ({a['n_decisive']} decisive docs)", size="xs", c="dimmed"), dmc.Title(pct(a["relevance_agreement"]), order=3)]),
        card([dmc.Text("Within 1 point", size="xs", c="dimmed"), dmc.Title(pct(a["within_one"]), order=3)])])
    cap = ("UNCALIBRATED: fewer than %d docs scored by both, so these numbers are rough." % cmp.JUDGE_MIN_CALIBRATION_N
           if a["status"] == "uncalibrated" else "Enough shared docs to read the agreement, but the interval is still wide.")
    return tiles, cap


@callback(Output("export-msg", "children"), Output("export-preview", "children"), Input("export-btn", "n_clicks"),
          State("search-select", "value"), State("version-select", "value"), State("frac", "value"), State("max-n", "value"),
          State("n-closest", "value"), State("n-farthest", "value"), prevent_initial_call=True)
def export_brief(_, search, version, frac, max_n, n_closest, n_farthest):
    if not (search and version):
        return "Select a search and version first.", ""
    try:
        s = load_search(f"kwq_test/{search}.yaml")
    except FileNotFoundError:
        return f"kwq_test/{search}.yaml not found (run from the project root).", ""
    v = s.get(version)
    out = cmp.export_llm_feedback(search, version, v.kwq, s.relevance_definition, frac or cmp.DEFAULT_FRAC, max_n, *_sel(n_closest, n_farthest))
    return f"Saved {out}", out.read_text()


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
