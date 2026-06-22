"""Data profiling and statistics module."""

import polars as pl
import streamlit as st


def render_profile(dataframes: dict[str, pl.DataFrame]) -> None:
    """Render data profile statistics for the loaded tables."""
    st.header("Data Profile")

    if not dataframes:
        st.info("No data loaded yet. Upload files first.")
        return

    table_name = st.selectbox("Select table to profile", list(dataframes.keys()))
    df = dataframes[table_name]

    st.subheader(f"Table: `{table_name}`")

    col1, col2, col3 = st.columns(3)
    col1.metric("Rows", f"{df.height:,}")
    col2.metric("Columns", df.width)
    col3.metric("Memory (est.)", _estimate_memory(df))

    st.subheader("Schema")
    schema_rows = [{"Column": name, "Type": str(dtype)} for name, dtype in df.schema.items()]
    st.dataframe(schema_rows, use_container_width=True)

    st.subheader("Sample Data (first 100 rows)")
    st.dataframe(df.head(100), use_container_width=True)

    st.subheader("Column Statistics")
    stats = _compute_stats(df)
    st.dataframe(stats, use_container_width=True)

    st.subheader("Missing Values")
    _render_nulls(df)


def _compute_stats(df: pl.DataFrame) -> list[dict]:
    """Compute per-column statistics."""
    rows = []
    for col in df.columns:
        series = df[col]
        null_count = series.null_count()
        null_pct = round(null_count / df.height * 100, 1) if df.height else 0.0
        unique_count = series.n_unique()

        row: dict = {
            "Column": col,
            "Type": str(series.dtype),
            "Nulls": null_count,
            "Null %": null_pct,
            "Unique": unique_count,
        }

        if series.dtype in (
            pl.Int8, pl.Int16, pl.Int32, pl.Int64,
            pl.UInt8, pl.UInt16, pl.UInt32, pl.UInt64,
            pl.Float32, pl.Float64,
        ):
            non_null = series.drop_nulls()
            if len(non_null) > 0:
                row["Min"] = round(float(non_null.min()), 4)
                row["Max"] = round(float(non_null.max()), 4)
                row["Mean"] = round(float(non_null.mean()), 4)
                row["Std"] = round(float(non_null.std()), 4)
                row["Median"] = round(float(non_null.median()), 4)
            else:
                row.update({"Min": None, "Max": None, "Mean": None, "Std": None, "Median": None})
        elif series.dtype == pl.String:
            non_null = series.drop_nulls()
            if len(non_null) > 0:
                lengths = non_null.str.len_chars()
                row["Min"] = int(lengths.min())
                row["Max"] = int(lengths.max())
                row["Mean"] = round(float(lengths.mean()), 1)
            else:
                row.update({"Min": None, "Max": None, "Mean": None})
            row["Std"] = None
            row["Median"] = None

        rows.append(row)
    return rows


def _render_nulls(df: pl.DataFrame) -> None:
    """Render a bar chart of null counts per column."""
    import plotly.graph_objects as go

    null_counts = {col: df[col].null_count() for col in df.columns}
    cols = list(null_counts.keys())
    counts = list(null_counts.values())

    if sum(counts) == 0:
        st.success("No missing values found.")
        return

    fig = go.Figure(
        go.Bar(x=cols, y=counts, marker_color="salmon")
    )
    fig.update_layout(
        xaxis_title="Column",
        yaxis_title="Null Count",
        height=350,
        margin=dict(t=20, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)


def _estimate_memory(df: pl.DataFrame) -> str:
    """Estimate memory usage of a DataFrame."""
    try:
        total = sum(
            df[col].estimated_size() for col in df.columns
        )
        if total < 1024:
            return f"{total} B"
        if total < 1024 ** 2:
            return f"{total / 1024:.1f} KB"
        return f"{total / 1024 ** 2:.1f} MB"
    except Exception:
        return "N/A"
