"""Query execution with strict read-only (SELECT-only) enforcement.

Validation happens in two layers:

1. Statically, via ``sqlparse``: exactly one statement, and its first
   meaningful token must be SELECT or WITH (a CTE that itself must resolve
   to a SELECT). Any DML/DDL keyword (INSERT, UPDATE, DELETE, MERGE, DROP,
   ALTER, CREATE, TRUNCATE, GRANT, REVOKE, CALL, EXEC/EXECUTE) anywhere in
   the statement rejects it outright — this also blocks smuggling a second
   statement in via a semicolon or a data-modifying CTE.
2. At the connection level, the DB-API connection is set read-only/
   autocommit-disabled where the driver supports it, as defense in depth.

No approach is airtight against a sufficiently adversarial database dialect,
so this is "reasonable safety for a trusted internal tool", not a security
boundary against hostile input.
"""

from __future__ import annotations

import importlib
import shutil
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import pandas as pd
import sqlparse
from loguru import logger
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

_FORBIDDEN_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "MERGE",
    "DROP",
    "ALTER",
    "CREATE",
    "TRUNCATE",
    "GRANT",
    "REVOKE",
    "CALL",
    "EXEC",
    "EXECUTE",
    "REPLACE",
    "ATTACH",
    "DETACH",
    "VACUUM",
    "PRAGMA",
}

_ALLOWED_LEADING = {"SELECT", "WITH"}

# Maps the DB-API module name SQLAlchemy tries to import to the PyPI
# distribution that provides it, for the drivers this project knows about.
# Used only to offer a runtime "install this for me" prompt in the GUI.
# This only works for a plain `uv`/venv install with a real Python
# interpreter behind it — it does NOT apply to a Nuitka-compiled build,
# which has no package environment to install into. For a compiled build,
# install every driver you need to support *before* running Nuitka so it
# gets baked into the bundle.
KNOWN_DRIVER_PACKAGES: dict[str, str] = {
    "psycopg2": "psycopg2-binary",
    "pymysql": "PyMySQL",
    "MySQLdb": "mysqlclient",
    "pyodbc": "pyodbc",
    "cx_Oracle": "cx_Oracle",
    "oracledb": "oracledb",
}


class NotASelectError(ValueError):
    """Raised when the provided SQL is not a single read-only SELECT."""


class QueryExecutionError(RuntimeError):
    """Raised when a validated query fails to execute against the database."""


class MissingDriverError(RuntimeError):
    """Raised when a datasource needs a DB-API driver that isn't installed.

    ``module_name`` is the Python module SQLAlchemy tried to import (e.g.
    ``psycopg2``). ``pip_package`` is the best-guess PyPI package that
    provides it, if this project recognizes the module name; otherwise
    ``None`` (the caller can still try installing ``module_name`` itself,
    but should warn that it's a guess).
    """

    def __init__(self, module_name: str, pip_package: str | None):
        self.module_name = module_name
        self.pip_package = pip_package
        super().__init__(
            f"Database driver module '{module_name}' is not installed"
            + (f" (pip package: {pip_package})." if pip_package else ".")
        )


def validate_select_only(sql: str) -> str:
    """Validate that ``sql`` is exactly one SELECT (optionally via WITH/CTE).

    Returns the cleaned, single statement on success; raises
    :class:`NotASelectError` otherwise.
    """
    if not sql or not sql.strip():
        raise NotASelectError("No SQL provided.")

    statements = [s for s in sqlparse.parse(sql) if not _is_blank(s)]
    if len(statements) == 0:
        raise NotASelectError("No SQL statement found.")
    if len(statements) > 1:
        raise NotASelectError(
            "Only a single SELECT statement is allowed (remove extra statements/semicolons)."
        )

    stmt = statements[0]

    first_keyword = _first_meaningful_keyword(stmt)
    if first_keyword is None or first_keyword.upper() not in _ALLOWED_LEADING:
        raise NotASelectError("Only SELECT statements (optionally starting with WITH) are allowed.")

    upper_sql = stmt.value.upper()
    for kw in _FORBIDDEN_KEYWORDS:
        if _contains_word(upper_sql, kw):
            raise NotASelectError(f"Statement contains a disallowed keyword: {kw}.")

    cleaned = stmt.value.strip().rstrip(";").strip()
    return cleaned


def _is_blank(stmt: sqlparse.sql.Statement) -> bool:
    return not stmt.value.strip()


def _first_meaningful_keyword(stmt: sqlparse.sql.Statement) -> str | None:
    for token in stmt.tokens:
        if token.is_whitespace or isinstance(token, sqlparse.sql.Comment):
            continue
        if token.ttype in sqlparse.tokens.Keyword or token.ttype is sqlparse.tokens.DML:
            return str(token.value)
        # First real token wasn't a keyword at all (e.g. a stray identifier).
        return None
    return None


def _contains_word(upper_sql: str, word: str) -> bool:
    import re

    return re.search(rf"\b{word}\b", upper_sql) is not None


@dataclass
class QueryResult:
    dataframe: pd.DataFrame
    row_count: int
    duration_seconds: float


def make_engine(url: URL | str) -> Engine:
    """Create a SQLAlchemy engine, translating a missing-driver import
    failure into a :class:`MissingDriverError` the GUI can act on."""
    try:
        return create_engine(url)
    except ModuleNotFoundError as exc:
        module_name = exc.name or str(exc)
        pip_package = KNOWN_DRIVER_PACKAGES.get(module_name)
        raise MissingDriverError(module_name, pip_package) from exc


def install_driver_package(pip_package: str) -> None:
    """Install ``pip_package`` into the *current* Python environment.

    Only meaningful for a normal `uv`/venv install with a real interpreter
    behind it — not for a Nuitka-compiled build, which has no package
    environment to install into (all drivers must be installed before the
    Nuitka build runs, so they get baked into the bundle).

    Prefers ``uv pip install`` (this project's venvs, being uv-managed,
    don't ship ``pip`` itself) and falls back to ``python -m pip`` if a
    plain pip-based virtualenv is in use instead. Raises ``RuntimeError``
    on failure (network issues, neither tool available, permission
    errors, etc.) with the underlying output attached.
    """
    uv_path = shutil.which("uv")
    if uv_path:
        command = [uv_path, "pip", "install", "--python", sys.executable, pip_package]
    else:
        command = [sys.executable, "-m", "pip", "install", "--quiet", pip_package]

    logger.info("Installing driver package '{}' via: {}", pip_package, " ".join(command))
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        logger.error("Driver install failed: {}", result.stderr)
        raise RuntimeError(
            f"Failed to install '{pip_package}':\n{result.stderr.strip() or result.stdout.strip()}"
        )
    logger.info("Installed driver package '{}'", pip_package)
    importlib.invalidate_caches()


@contextmanager
def _read_only_connection(engine: Engine) -> Iterator[Any]:
    """Open a connection and, best-effort, mark the transaction read-only."""
    with engine.connect() as conn:
        dialect = engine.dialect.name
        try:
            if dialect == "postgresql":
                conn.execute(text("SET TRANSACTION READ ONLY"))
            elif dialect == "mysql":
                conn.execute(text("SET SESSION TRANSACTION READ ONLY"))
            # sqlite, mssql, oracle: no universal equivalent; rely on
            # static validation only for these dialects.
        except SQLAlchemyError as exc:
            logger.debug("Could not set read-only transaction mode: {}", exc)
        yield conn


def run_query(engine: Engine, sql: str, *, params: dict[str, Any] | None = None) -> QueryResult:
    """Validate and execute ``sql``, returning results as a DataFrame."""
    import time

    cleaned = validate_select_only(sql)
    logger.info("Executing SELECT ({} chars)", len(cleaned))

    start = time.perf_counter()
    try:
        with _read_only_connection(engine) as conn:
            df = pd.read_sql_query(text(cleaned), conn, params=params)
    except SQLAlchemyError as exc:
        logger.error("Query execution failed: {}", exc)
        raise QueryExecutionError(str(exc)) from exc

    duration = time.perf_counter() - start
    logger.info("Query returned {} row(s) in {:.3f}s", len(df), duration)
    return QueryResult(dataframe=df, row_count=len(df), duration_seconds=duration)
