"""Export a query result DataFrame to CSV, Excel, or DuckDB."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
from loguru import logger

DEFAULT_TABLE_NAME = "results"

_DUCKDB_SUFFIXES = (".duckdb", ".db")


class ExportError(Exception):
    """Raised when writing the export file fails."""


def export_dataframe(
    df: pd.DataFrame, path: str | Path, *, table_name: str = DEFAULT_TABLE_NAME
) -> Path:
    """Export ``df`` to ``path``. Format is inferred from the file extension.

    Supported extensions: .csv, .xlsx, .xls, .duckdb, .db

    ``table_name`` is only used for DuckDB exports, where it names the table
    the rows are written to (replacing any existing table of that name in
    the file).
    """
    p = Path(path)
    suffix = p.suffix.lower()

    try:
        if suffix == ".csv":
            df.to_csv(p, index=False)
        elif suffix in (".xlsx", ".xls"):
            df.to_excel(p, index=False, engine="openpyxl" if suffix == ".xlsx" else None)
        elif suffix in _DUCKDB_SUFFIXES:
            _export_duckdb(df, p, table_name)
        else:
            raise ExportError(
                f"Unsupported export extension '{suffix}'. Use .csv, .xlsx, or .duckdb."
            )
    except OSError as exc:
        raise ExportError(f"Could not write file {p}: {exc}") from exc

    logger.info("Exported {} row(s) to {}", len(df), p)
    return p


def _export_duckdb(df: pd.DataFrame, path: Path, table_name: str) -> None:
    if not table_name or not table_name.strip():
        raise ExportError("A table name is required for DuckDB export.")

    quoted_table = '"' + table_name.replace('"', '""') + '"'
    con = duckdb.connect(str(path))
    try:
        con.execute(f"CREATE OR REPLACE TABLE {quoted_table} AS SELECT * FROM df")
    except duckdb.Error as exc:
        raise ExportError(f"Could not write DuckDB table '{table_name}': {exc}") from exc
    finally:
        con.close()
