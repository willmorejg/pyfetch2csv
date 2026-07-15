# pyfetch2csv

**pyfetch2csv** is a small desktop GUI application for safely running
read-only SQL queries against a configured database and exporting the
results to CSV, Excel, or DuckDB.

## Why

Analysts and engineers often need a quick, no-frills way to run a `SELECT`
against a database and get a spreadsheet out — without opening a full SQL
IDE, and without any risk of accidentally running something destructive.
pyfetch2csv is built around that one job:

1. Pick (or configure) a data source.
2. Paste a `SELECT` statement.
3. Execute it.
4. Export the results to `.csv`, `.xlsx`, or `.duckdb`.

## Safety model

Before any SQL reaches the database, pyfetch2csv parses it with
[`sqlparse`](https://sqlparse.readthedocs.io/) and enforces:

- Exactly one statement (no stacked statements via `;`).
- The statement must start with `SELECT` or `WITH` (a CTE feeding a
  `SELECT`).
- The statement must not contain any DML/DDL keyword anywhere
  (`INSERT`, `UPDATE`, `DELETE`, `MERGE`, `DROP`, `ALTER`, `CREATE`,
  `TRUNCATE`, `GRANT`, `REVOKE`, `CALL`, `EXEC`, `EXECUTE`, and a few
  dialect-specific ones).

As defense in depth, where the database dialect supports it (PostgreSQL,
MySQL), the connection additionally sets the transaction to read-only
before running the query.

This is "reasonable safety for a trusted internal tool," not a hard
security boundary — see [Configuration](configuration.md) for notes on
using a read-only database role for further protection.

## Next steps

- [Configuration](configuration.md) — setting up data sources via YAML or
  the GUI.
- [Usage](usage.md) — running queries and exporting results.
- [Development](development.md) — running tests, linting, and building docs.
