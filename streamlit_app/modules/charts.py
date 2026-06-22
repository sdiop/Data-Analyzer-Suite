"""Charts and histogram visualisation module."""

import polars as pl
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


_NUMERIC_TYPES = (
    pl.Int8, pl.Int16, pl.Int32, pl.Int64,
    pl.UInt8, pl.UInt16, pl.UInt32, pl.UInt64,
    pl.Float32, pl.Float64,
)


def render_charts(dataframes: dict[str, pl.DataFrame]) -> None:
    """Render chart and histogram visualisations."""
    st.header("Charts & Histograms")

    if not dataframes:
        st.info("No data loaded yet. Upload files first.")
        return

    table_name = st.selectbox("Select table", list(dataframes.keys()), key="chart_table")
    df = dataframes[table_name]

    numeric_cols = [col for col in df.columns if df[col].dtype in _NUMERIC_TYPES]
    all_cols = df.columns

    tab_hist, tab_scatter, tab_bar, tab_line, tab_box = st.tabs(
        ["Histogram", "Scatter", "Bar / Count", "Line", "Box Plot"]
    )

    with tab_hist:
        _render_histogram(df, numeric_cols)

    with tab_scatter:
        _render_scatter(df, numeric_cols)

    with tab_bar:
        _render_bar(df, all_cols, numeric_cols)

    with tab_line:
        _render_line(df, all_cols, numeric_cols)

    with tab_box:
        _render_box(df, numeric_cols)


def _render_histogram(df: pl.DataFrame, numeric_cols: list[str]) -> None:
    if not numeric_cols:
        st.info("No numeric columns available for histogram.")
        return

    col = st.selectbox("Column", numeric_cols, key="hist_col")
    bins = st.slider("Number of bins", 5, 200, 30, key="hist_bins")

    data = df[col].drop_nulls().to_list()
    fig = go.Figure(go.Histogram(x=data, nbinsx=bins, marker_color="#636EFA"))
    fig.update_layout(
        xaxis_title=col, yaxis_title="Count",
        bargap=0.05, height=400, margin=dict(t=30, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_scatter(df: pl.DataFrame, numeric_cols: list[str]) -> None:
    if len(numeric_cols) < 2:
        st.info("Need at least 2 numeric columns for a scatter plot.")
        return

    c1, c2, c3 = st.columns(3)
    x_col = c1.selectbox("X axis", numeric_cols, key="scatter_x")
    y_col = c2.selectbox("Y axis", numeric_cols, index=min(1, len(numeric_cols) - 1), key="scatter_y")
    color_col = c3.selectbox("Color by (optional)", ["None"] + list(df.columns), key="scatter_color")

    sample = df.select(
        [x_col, y_col] + ([color_col] if color_col != "None" else [])
    ).drop_nulls()

    MAX_POINTS = 5000
    if sample.height > MAX_POINTS:
        sample = sample.sample(MAX_POINTS, seed=42)
        st.caption(f"Showing a random sample of {MAX_POINTS:,} rows.")

    pandas_df = sample.to_pandas()
    fig = px.scatter(
        pandas_df, x=x_col, y=y_col,
        color=color_col if color_col != "None" else None,
        opacity=0.6, height=420,
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_bar(df: pl.DataFrame, all_cols: list[str], numeric_cols: list[str]) -> None:
    cat_cols = [c for c in all_cols if c not in numeric_cols]

    if not cat_cols and not all_cols:
        st.info("No columns available.")
        return

    group_options = cat_cols if cat_cols else all_cols
    c1, c2 = st.columns(2)
    group_col = c1.selectbox("Group by (X axis)", group_options, key="bar_group")
    value_mode = c2.radio("Value", ["Count rows", "Sum / Avg numeric"], key="bar_mode", horizontal=True)

    top_n = st.slider("Top N categories", 5, 50, 20, key="bar_topn")

    if value_mode == "Count rows":
        agg = (
            df.group_by(group_col)
            .agg(pl.len().alias("count"))
            .sort("count", descending=True)
            .head(top_n)
        )
        fig = px.bar(agg.to_pandas(), x=group_col, y="count", height=400)
    else:
        if not numeric_cols:
            st.info("No numeric columns to aggregate.")
            return
        val_col = st.selectbox("Numeric column", numeric_cols, key="bar_val")
        agg_fn = st.radio("Aggregation", ["Sum", "Mean"], key="bar_agg", horizontal=True)
        if agg_fn == "Sum":
            agg = df.group_by(group_col).agg(pl.col(val_col).sum().alias("value"))
        else:
            agg = df.group_by(group_col).agg(pl.col(val_col).mean().alias("value"))
        agg = agg.sort("value", descending=True).head(top_n)
        fig = px.bar(agg.to_pandas(), x=group_col, y="value", height=400)

    st.plotly_chart(fig, use_container_width=True)


def _render_line(df: pl.DataFrame, all_cols: list[str], numeric_cols: list[str]) -> None:
    if not numeric_cols:
        st.info("No numeric columns available for line chart.")
        return

    c1, c2 = st.columns(2)
    x_col = c1.selectbox("X axis", all_cols, key="line_x")
    y_cols = c2.multiselect("Y axis (one or more)", numeric_cols, default=numeric_cols[:1], key="line_y")

    if not y_cols:
        st.info("Select at least one Y column.")
        return

    sample = df.select([x_col] + y_cols).drop_nulls().head(5000)
    fig = px.line(sample.to_pandas(), x=x_col, y=y_cols, height=420)
    st.plotly_chart(fig, use_container_width=True)


def _render_box(df: pl.DataFrame, numeric_cols: list[str]) -> None:
    if not numeric_cols:
        st.info("No numeric columns available for box plot.")
        return

    cols = st.multiselect("Columns", numeric_cols, default=numeric_cols[:3], key="box_cols")
    if not cols:
        st.info("Select at least one column.")
        return

    sample = df.select(cols).drop_nulls()
    import pandas as pd
    melted = sample.to_pandas().melt(var_name="Column", value_name="Value")
    fig = px.box(melted, x="Column", y="Value", height=420)
    st.plotly_chart(fig, use_container_width=True)
