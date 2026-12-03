"""Plotly figure builders for the dashboard. Pure functions of DataFrames, so they can be tested without a browser."""
import textwrap

import pandas as pd
import plotly.graph_objects as go
from ds_dash_support.themes.base.dimensions_color_palettes import primary_colors

C = list(primary_colors)
REF_COLORS = {"Random (Dimensions Overall)": "#8C8C8C", "FoR (Lvl. 2)": "#43A287", "OpenAlex (Lvl. 2)": "#BC73E7"}


def empty_figure(message: str = "No data for this selection") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, xref="paper", yref="paper", x=0.5, y=0.5)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def _style(fig: go.Figure, title: str, ytitle: str = "", height: int = 340) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0.01, font=dict(size=15)), height=height, margin=dict(l=50, r=20, t=50, b=70),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="center", x=0.5),  # horizontal, below the axis
        yaxis_title=ytitle, plot_bgcolor="white", paper_bgcolor="white")
    fig.update_xaxes(showgrid=False, type="category")
    fig.update_yaxes(gridcolor="#eeeeee")
    return fig


def fig_counts(m: pd.DataFrame) -> go.Figure:
    if m.empty:
        return empty_figure()
    fig = go.Figure()
    for col, name, color in (("n_publication", "Publications", C[0]), ("n_patent", "Patents", C[1])):
        if m[col].fillna(0).sum() > 0:
            fig.add_bar(x=m["version"], y=m[col], name=name, marker_color=color)
    fig.update_layout(barmode="stack")
    return _style(fig, "Documents by version and type", "documents")


def fig_counts_by_class(dist: pd.DataFrame, m: pd.DataFrame) -> go.Figure:
    """Documents per version stacked by publication type (article, preprint, proceeding, chapter, ...)."""
    if dist.empty:
        return fig_counts(m)
    order = dist.groupby("name")["count"].sum().sort_values(ascending=False).index
    fig = go.Figure()
    for i, cls in enumerate(order):
        g = dist[dist["name"] == cls]
        fig.add_bar(x=g["version"], y=g["count"], name=cls, marker_color=C[i % len(C)])
    fig.update_layout(barmode="stack")
    return _style(fig, "Documents by version and publication type", "documents")


def fig_entropy(m: pd.DataFrame, bands: pd.DataFrame, show: list[str]) -> go.Figure:
    """Entropy per version (mean of replicates, bar = min to max) with toggleable reference bands (median, 5th-95th pct)."""
    if m.empty or m["concept_entropy"].dropna().empty:
        return empty_figure("No entropy yet. Run a version first.")
    fig = go.Figure()
    err = dict(type="data", symmetric=False,
               array=(m["entropy_max"] - m["concept_entropy"]).fillna(0), arrayminus=(m["concept_entropy"] - m["entropy_min"]).fillna(0))
    fig.add_scatter(x=m["version"], y=m["concept_entropy"], mode="lines+markers", name="kwq versions (mean, min to max)",
                    error_y=err, line=dict(color=C[0], width=3), marker=dict(size=9))
    for _, r in bands[bands["taxonomy"].isin(show)].iterrows():
        col = REF_COLORS.get(r["taxonomy"], "#999999")
        fig.add_hrect(y0=r["p05"], y1=r["p95"], fillcolor=col, opacity=0.10, line_width=0)
        fig.add_hline(y=r["median"], line=dict(color=col, dash="dash", width=2))
        fig.add_scatter(x=[None], y=[None], mode="lines", line=dict(color=col, dash="dash"),
                        name=f"{r['taxonomy']}: median {r['median']:.2f} (band = 5th to 95th pct)")
    fig.update_layout(legend=dict(y=-0.25))
    return _style(fig, "Concept entropy by version (bits, relevance >= 0.5)", "entropy (bits)", height=420)


def fig_cosine(m: pd.DataFrame) -> go.Figure:
    if m.empty or (m["cos_centroid_mean"].dropna().empty and m["cos_def_mean"].dropna().empty):
        return empty_figure("No embedding scores yet.")
    fig = go.Figure()
    fig.add_scatter(x=m["version"], y=m["cos_centroid_mean"], mode="lines+markers", name="to sample centroid (tightness)", line=dict(color=C[0]))
    fig.add_scatter(x=m["version"], y=m["cos_def_mean"], mode="lines+markers", name="to topic definition (on-topic)", line=dict(color=C[1]))
    fig.add_scatter(x=m["version"], y=m["cos_def_p05"], mode="lines+markers", name="to definition, 5th pct (worst tail)", line=dict(color=C[1], dash="dot"))
    if "cos_hyde_mean" in m and not m["cos_hyde_mean"].dropna().empty:  # fixed topic reference, so comparable across versions
        fig.add_scatter(x=m["version"], y=m["cos_hyde_mean"], mode="lines+markers", name="to HyDE centroid (on-topic)", line=dict(color=C[3]))
        fig.add_scatter(x=m["version"], y=m["cos_hyde_p05"], mode="lines+markers", name="to HyDE centroid, 5th pct (worst tail)", line=dict(color=C[3], dash="dot"))
    return _style(fig, "Cosine similarity by version", "cosine")


def fig_overlap(m: pd.DataFrame) -> go.Figure:
    d = m.dropna(subset=["jaccard_vs_prev"])
    if d.empty:
        return empty_figure("Overlap needs at least two versions.")
    fig = go.Figure()
    fig.add_bar(x=d["version"], y=d["added_vs_prev"], name="added vs previous", marker_color=C[3])
    fig.add_bar(x=d["version"], y=-d["dropped_vs_prev"], name="dropped vs previous", marker_color=C[6])
    fig.add_scatter(x=d["version"], y=d["jaccard_vs_prev"], name="Jaccard (right axis)", yaxis="y2", mode="lines+markers", line=dict(color=C[0]))
    fig.update_layout(barmode="relative", yaxis2=dict(overlaying="y", side="right", range=[0, 1], title=dict(text="Jaccard", standoff=12),
                                                      showgrid=False, automargin=True))
    fig = _style(fig, "Change vs previous version", "documents")
    fig.update_layout(margin=dict(r=75))  # _style's 20px right margin let the second axis run over its title
    return fig


def fig_year(dist: pd.DataFrame) -> go.Figure:
    if dist.empty:
        return empty_figure()
    fig = go.Figure()
    for i, (v, g) in enumerate(dist.assign(year=lambda d: d["name"].astype(int)).sort_values("year").groupby("version", sort=False)):
        fig.add_scatter(x=g["year"], y=g["count"], mode="lines", name=v, line=dict(color=C[i % len(C)]))
    fig = _style(fig, "Documents by publication year", "documents")
    fig.update_xaxes(type="linear")
    return fig


def _wrap(label: str, width: int = 26) -> str:
    """Break a long category name over several lines (<br>) so an axis label is not cut off."""
    return "<br>".join(textwrap.wrap(str(label), width)) or str(label)


def fig_for(dist: pd.DataFrame, top: int = 10) -> go.Figure:
    if dist.empty:
        return empty_figure()
    dist = dist.assign(name=dist["name"].map(_wrap))
    share = dist.assign(share=lambda d: d["count"] / d.groupby("version")["count"].transform("sum"))
    keep = share.groupby("name")["share"].max().nlargest(top).index
    fig = go.Figure()
    for i, (v, g) in enumerate(share[share["name"].isin(keep)].groupby("version", sort=False)):
        fig.add_bar(y=g["name"], x=g["share"], name=v, orientation="h", marker_color=C[i % len(C)])
    fig.update_layout(barmode="group", xaxis_tickformat=".0%")
    fig = _style(fig, f"Field of Research (level 1) mix, top {top}", "", height=560)
    fig.update_yaxes(type="category", autorange="reversed", automargin=True)
    fig.update_layout(margin=dict(l=10))  # automargin widens the left side to fit the wrapped labels
    fig.update_xaxes(type="linear", title="share of documents")
    return fig


def fig_precision(p: pd.DataFrame) -> go.Figure:
    d = p.dropna(subset=["precision"])
    if d.empty:
        return empty_figure("No labels yet. Label docs on the Spot-check tab.")
    fig = go.Figure(go.Scatter(
        x=d["version"], y=d["precision"], mode="markers", marker=dict(size=11, color=C[0]), name="estimated precision",
        error_y=dict(type="data", symmetric=False, array=d["ci_high"] - d["precision"], arrayminus=d["precision"] - d["ci_low"]),
        text=[f"{r.n_relevant}/{r.n_relevant + r.n_not_relevant} relevant" for r in d.itertuples()], hovertemplate="%{x}: %{y:.1%} (%{text})<extra></extra>"))
    fig.update_yaxes(range=[0, 1], tickformat=".0%")
    return _style(fig, "Estimated precision by version (95% Wilson interval)", "precision")


def fig_map(sample: pd.DataFrame, xy: pd.DataFrame, color_by: str, clusters: pd.DataFrame | None = None) -> go.Figure:
    """2D UMAP of the embedded sample. Spot-check docs are drawn large; the rest are small grey context points.

    `clusters` (cmp.cluster_labels) adds a text label on each outlying cluster (farthest 25% from the sample centroid)."""
    if xy.empty:
        return empty_figure("No embeddings for this version.")
    # xy may carry title/pub_year/url for every point (cmp.map_points); the sample's own columns win for spot-check docs.
    d = xy[["id", "x", "y"]].merge(sample[["id", "title", "pub_year", "url", "label", "score", "selection_type", "cos_to_definition", "cos_to_hyde_centroid", "cosine_to_centroid"]], on="id", how="left")
    in_sample = d["selection_type"].notna()
    ctx, spot = d[~in_sample], d[in_sample]
    if {"title", "url"} <= set(xy.columns):  # context points: hover = title, year, id, link (no scores, so blind mode stays blind)
        ctx = ctx[["id", "x", "y"]].merge(xy[["id", "title", "pub_year", "url"]], on="id", how="left")
        ctx_text = [f"<b>{t}</b><br>{y} | {i}<br>{u}" for t, y, i, u in zip(ctx["title"], ctx["pub_year"], ctx["id"], ctx["url"])]
        fig_ctx = dict(customdata=ctx[["id", "url", "title"]].to_numpy(), text=ctx_text, hovertemplate="%{text}<extra></extra>")
    else:
        fig_ctx = dict(hoverinfo="skip")
    fig = go.Figure()
    fig.add_scatter(x=ctx["x"], y=ctx["y"], mode="markers", name="other embedded docs", marker=dict(size=4, color="#d9d9d9"), **fig_ctx)
    # BLIND mode (color_by == "label"): hover omits the cosine scores so they cannot bias hand-scoring.
    blind = color_by == "label"
    hover = [f"<b>{t}</b><br>{y}" + ("" if blind else f" | cos def {cd:.2f} | cos centroid {cc:.2f}")
             + (f" | score {int(sc)}" if sc == sc else "") + f"<br>{u}" for t, y, cd, cc, sc, u in
             zip(spot["title"], spot["pub_year"], spot["cos_to_definition"], spot["cosine_to_centroid"], spot["score"], spot["url"])]
    if color_by == "label":
        cmap = {"relevant": C[3], "not_relevant": C[6], "borderline": C[1], "": "#8C8C8C"}
        names = {"relevant": "relevant (4-5)", "not_relevant": "not relevant (1-2)", "borderline": "borderline (3)", "": "unanswered"}
        for lab, g in spot.groupby("label"):
            idx = [i for i, l in zip(range(len(spot)), spot["label"]) if l == lab]
            fig.add_scatter(x=g["x"], y=g["y"], mode="markers", name=names[lab], customdata=g[["id", "url", "title"]].to_numpy(),
                            text=[hover[i] for i in idx], hovertemplate="%{text}<extra></extra>", marker=dict(size=9, color=cmap[lab], line=dict(width=1, color="white")))
    elif color_by == "selection_type":
        cmap = {"random": C[0], "closest": C[3], "farthest": C[6]}
        for typ, g in spot.groupby("selection_type"):
            idx = [i for i, t in enumerate(spot["selection_type"]) if t == typ]
            fig.add_scatter(x=g["x"], y=g["y"], mode="markers", name=typ, customdata=g[["id", "url", "title"]].to_numpy(),
                            text=[hover[i] for i in idx], hovertemplate="%{text}<extra></extra>",
                            marker=dict(size=9, color=cmap.get(typ, "#8C8C8C"), line=dict(width=1, color="white")))
    else:
        col = color_by  # cos_to_definition | cos_to_hyde_centroid | cosine_to_centroid
        fig.add_scatter(x=spot["x"], y=spot["y"], mode="markers", name="spot-check sample", customdata=spot[["id", "url", "title"]].to_numpy(),
                        text=hover, hovertemplate="%{text}<extra></extra>",
                        marker=dict(size=9, color=spot[col], colorscale="Viridis", showscale=True, colorbar=dict(title=col.replace("_", " ")), line=dict(width=1, color="white")))
    if clusters is not None:
        for r in clusters[clusters["outlying"]].itertuples():
            fig.add_annotation(x=r.x, y=r.y, text=f"<b>{r.label}</b><br>cluster of {r.n} | dist {r.dist:.2f}", showarrow=False, align="center",
                               font=dict(size=11, color="#333"), bgcolor="rgba(255,255,255,0.85)", bordercolor=C[6], borderwidth=1, borderpad=3)
    fig.update_layout(height=560, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white", title=dict(text="Embedding map (UMAP)", x=0.01),
                      legend=dict(orientation="h", yanchor="top", y=-0.02, xanchor="center", x=0.5))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def fig_judge_precision(m: pd.DataFrame) -> go.Figure:
    """LLM-judge precision per version (stratified over SOLR-score bands), with its 95% interval. Needs no hand labels."""
    d = m.dropna(subset=["judge_precision"]) if "judge_precision" in m else m.iloc[0:0]
    if d.empty:
        return empty_figure("No judged versions yet. Run kwq.run without --skip-judge.")
    fig = go.Figure(go.Scatter(
        x=d["version"], y=d["judge_precision"], mode="lines+markers", marker=dict(size=11, color=C[1]), line=dict(color=C[1], width=2), name="judge precision",
        error_y=dict(type="data", symmetric=False, array=d["judge_ci_high"] - d["judge_precision"], arrayminus=d["judge_precision"] - d["judge_ci_low"]),
        text=[f"{int(n)} docs judged | {int(nd):,} results" for n, nd in zip(d["judge_n"], d["n_docs"])],
        hovertemplate="%{x}: %{y:.1%} (%{text})<extra></extra>"))
    fig.update_yaxes(range=[0, 1], tickformat=".0%")
    return _style(fig, "LLM-judge precision by version (95% interval)", "precision")


def fig_band_precision(b: pd.DataFrame) -> go.Figure:
    """Judge precision inside each SOLR-score band (1 = top-scoring 20% ... 5 = lowest 20%), grouped by version."""
    d = b.dropna(subset=["precision"]) if not b.empty else b
    if d.empty:
        return empty_figure("No judged versions yet. Run kwq.run without --skip-judge.")
    fig = go.Figure()
    labels = {1: "1 (top)", 2: "2", 3: "3", 4: "4", 5: "5 (lowest)"}
    for i, (v, g) in enumerate(d.groupby("version", sort=False)):
        fig.add_bar(x=[labels.get(int(x), str(x)) for x in g["band"]], y=g["precision"], name=v, marker_color=C[i % len(C)],
                    error_y=dict(type="data", symmetric=False, array=g["ci_high"] - g["precision"], arrayminus=g["precision"] - g["ci_low"]),
                    text=[f"{int(r.n_relevant)}/{int(r.n_relevant + r.n_not_relevant)}" for r in g.itertuples()],
                    hovertemplate="band %{x}: %{y:.0%} (%{text} relevant)<extra>" + str(v) + "</extra>")
    fig.update_layout(barmode="group")
    fig.update_yaxes(range=[0, 1], tickformat=".0%")
    fig = _style(fig, "Judge precision by SOLR-score band", "precision")
    fig.update_xaxes(title="SOLR-score band (equal-size quintiles within each version)")
    return fig
