"""File upload and parsing module."""

import polars as pl
import streamlit as st
from io import BytesIO

from modules.db import log_upload


SUPPORTED_TYPES = ["csv", "xlsx", "xls"]


def render_uploader() -> dict[str, pl.DataFrame]:
    """Render the file uploader and return a dict of {filename: DataFrame}."""
    st.header("Upload Data Files")

    uploaded_files = st.file_uploader(
        "Upload CSV or Excel files",
        type=SUPPORTED_TYPES,
        accept_multiple_files=True,
        help="Supported formats: CSV, XLSX, XLS",
    )

    dataframes: dict[str, pl.DataFrame] = {}

    if not uploaded_files:
        st.info("Upload one or more files to get started.")
        return dataframes

    already_logged: set[str] = st.session_state.setdefault("logged_files", set())

    for file in uploaded_files:
        try:
            df = _parse_file(file)
            table_name = _to_table_name(file.name)
            dataframes[table_name] = df
            st.success(f"Loaded **{file.name}** → table `{table_name}` ({df.height:,} rows × {df.width} cols)")

            if file.name.lower().endswith(".csv") and file.name not in already_logged:
                log_upload(file.name, df.height, df.width)
                already_logged.add(file.name)
                st.caption(f"Logged **{file.name}** to the database.")

        except Exception as exc:
            st.error(f"Failed to load **{file.name}**: {exc}")

    return dataframes


def _parse_file(file) -> pl.DataFrame:
    """Parse an uploaded file into a Polars DataFrame."""
    name = file.name.lower()

    if name.endswith(".csv"):
        raw = file.read()
        return pl.read_csv(BytesIO(raw), infer_schema_length=1000, ignore_errors=True)

    if name.endswith((".xlsx", ".xls")):
        raw = file.read()
        return pl.read_excel(BytesIO(raw))

    raise ValueError(f"Unsupported file type: {file.name}")


def _to_table_name(filename: str) -> str:
    """Convert a filename to a safe SQL table name."""
    import re
    stem = filename.rsplit(".", 1)[0]
    safe = re.sub(r"[^a-zA-Z0-9_]", "_", stem)
    if safe and safe[0].isdigit():
        safe = "t_" + safe
    return safe or "table"
