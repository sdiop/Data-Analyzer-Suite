"""SQL query runner using DuckDB."""

import duckdb
import polars as pl
import streamlit as st


_DEFAULT_QUERY = "SELECT * FROM {table} LIMIT 100"


def render_sql_runner(dataframes: dict[str, pl.DataFrame]) -> pl.DataFrame | None:
    """Render the SQL query interface. Returns the query result DataFrame or None."""
    st.header("SQL Query")

    if not dataframes:
        st.info("No data loaded yet. Upload files first.")
        return None

    st.markdown("**Available tables:** " + ", ".join(f"`{t}`" for t in dataframes))

    default = _DEFAULT_QUERY.format(table=next(iter(dataframes)))
    query = st.text_area(
        "Enter SQL query",
        value=st.session_state.get("last_query", default),
        height=180,
        placeholder="SELECT * FROM my_table LIMIT 100",
    )

    col_run, col_clear = st.columns([1, 5])
    run = col_run.button("Run Query", type="primary")
    col_clear.button("Clear", on_click=_clear_result)

    if run and query.strip():
        st.session_state["last_query"] = query
        result = _execute(query, dataframes)
        if result is not None:
            st.session_state["query_result"] = result

    result_df: pl.DataFrame | None = st.session_state.get("query_result")

    if result_df is not None:
        st.success(f"Result: {result_df.height:,} rows × {result_df.width} cols")
        st.dataframe(result_df.head(5000), use_container_width=True)
        return result_df

    return None


def _execute(query: str, dataframes: dict[str, pl.DataFrame]) -> pl.DataFrame | None:
    """Execute a SQL query against the loaded DataFrames via DuckDB."""
    try:
        con = duckdb.connect(database=":memory:")
        for name, df in dataframes.items():
            con.register(name, df.to_arrow())

        arrow_result = con.execute(query).arrow()
        result = pl.from_arrow(arrow_result)
        con.close()
        return result

    except duckdb.Error as exc:
        st.error(f"SQL error: {exc}")
        return None
    except Exception as exc:
        st.error(f"Unexpected error: {exc}")
        return None


def _clear_result() -> None:
    st.session_state.pop("query_result", None)
