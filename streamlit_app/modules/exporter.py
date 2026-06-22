"""Export module — download results as CSV or Parquet."""

import io
import polars as pl
import streamlit as st


def render_exporter(dataframes: dict[str, pl.DataFrame], query_result: pl.DataFrame | None) -> None:
    """Render export options for loaded tables and SQL query results."""
    st.header("Export Data")

    if not dataframes and query_result is None:
        st.info("No data available to export. Upload files or run a query first.")
        return

    export_source = st.radio(
        "What to export?",
        ["Loaded table", "SQL query result"] if query_result is not None else ["Loaded table"],
        key="export_source",
        horizontal=True,
    )

    if export_source == "Loaded table":
        if not dataframes:
            st.info("No tables loaded.")
            return
        table_name = st.selectbox("Select table", list(dataframes.keys()), key="export_table")
        df = dataframes[table_name]
        filename_stem = table_name
    else:
        if query_result is None:
            st.info("No query result available. Run a SQL query first.")
            return
        df = query_result
        filename_stem = "query_result"

    st.markdown(f"**Preview** — {df.height:,} rows × {df.width} cols")
    st.dataframe(df.head(20), use_container_width=True)

    col_csv, col_parquet = st.columns(2)

    with col_csv:
        csv_bytes = _to_csv_bytes(df)
        st.download_button(
            label="Download CSV",
            data=csv_bytes,
            file_name=f"{filename_stem}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with col_parquet:
        parquet_bytes = _to_parquet_bytes(df)
        st.download_button(
            label="Download Parquet",
            data=parquet_bytes,
            file_name=f"{filename_stem}.parquet",
            mime="application/octet-stream",
            use_container_width=True,
        )


def _to_csv_bytes(df: pl.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.write_csv(buf)
    return buf.getvalue()


def _to_parquet_bytes(df: pl.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.write_parquet(buf)
    return buf.getvalue()
