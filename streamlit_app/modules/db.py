"""PostgreSQL database connection and upload logging."""

import os
import psycopg2
import psycopg2.extras
import streamlit as st
from datetime import datetime, timezone


def _get_connection():
    """Return a psycopg2 connection using DATABASE_URL from the environment."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Make sure the PostgreSQL database is provisioned."
        )
    return psycopg2.connect(url)


def log_upload(file_name: str, row_count: int, column_count: int) -> None:
    """Insert a row into uploaded_files for the given file."""
    sql = """
        INSERT INTO uploaded_files (file_name, upload_time, row_count, column_count)
        VALUES (%s, %s, %s, %s)
    """
    try:
        with _get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (file_name, datetime.now(timezone.utc), row_count, column_count))
            conn.commit()
    except Exception as exc:
        st.warning(f"Could not log upload to database: {exc}")


def fetch_upload_log() -> list[dict]:
    """Return all rows from uploaded_files ordered by most recent first."""
    sql = """
        SELECT id, file_name, upload_time, row_count, column_count
        FROM uploaded_files
        ORDER BY upload_time DESC
    """
    try:
        with _get_connection() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(sql)
                return [dict(row) for row in cur.fetchall()]
    except Exception as exc:
        st.warning(f"Could not fetch upload log: {exc}")
        return []
