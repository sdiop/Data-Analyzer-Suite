"""Main Streamlit application entry point."""

import streamlit as st

from modules.uploader import render_uploader
from modules.profiler import render_profile
from modules.sql_runner import render_sql_runner
from modules.charts import render_charts
from modules.exporter import render_exporter
from modules.db import fetch_upload_log


st.set_page_config(
    page_title="Data Explorer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    st.title("📊 Data Explorer")
    st.caption("Upload CSV or Excel files, profile your data, run SQL, explore charts, and export results.")

    with st.sidebar:
        st.title("Navigation")
        page = st.radio(
            "Go to",
            ["Upload", "Profile", "SQL Query", "Charts", "Export", "Upload Log"],
            label_visibility="collapsed",
        )
        st.divider()
        st.markdown("**Loaded tables**")
        if st.session_state.get("dataframes"):
            for name, df in st.session_state["dataframes"].items():
                st.markdown(f"- `{name}` ({df.height:,} rows)")
        else:
            st.caption("None yet")

    if page == "Upload":
        dataframes = render_uploader()
        if dataframes:
            st.session_state["dataframes"] = dataframes

    elif page == "Profile":
        render_profile(st.session_state.get("dataframes", {}))

    elif page == "SQL Query":
        result = render_sql_runner(st.session_state.get("dataframes", {}))
        if result is not None:
            st.session_state["query_result"] = result

    elif page == "Charts":
        render_charts(st.session_state.get("dataframes", {}))

    elif page == "Export":
        render_exporter(
            st.session_state.get("dataframes", {}),
            st.session_state.get("query_result"),
        )

    elif page == "Upload Log":
        st.header("Upload Log")
        st.caption("Every CSV file uploaded this session is recorded in PostgreSQL.")
        rows = fetch_upload_log()
        if rows:
            st.dataframe(rows, use_container_width=True)
        else:
            st.info("No uploads logged yet. Upload a CSV file to see it recorded here.")


if __name__ == "__main__":
    main()
