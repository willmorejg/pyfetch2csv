# Usage

## Launching

```bash
uv run pyfetch2csv
```

Add `--config path/to/file.yaml` to start with a specific datasource file,
or `--verbose` to also echo log messages to the console.

## Running a query

1. Pick a data source from the **Data source** dropdown at the top. If none
   are listed yet, click **Manage...** to add one (see
   [Configuration](configuration.md)).
2. Paste or type a `SELECT` statement into the SQL box.
3. Click **Execute**.
4. Results appear in the preview grid below, with the row count and query
   time shown in the status line. For very large result sets, only the
   first 500 rows are shown in the preview grid (the full result set is
   still exported).

If the SQL isn't a plain `SELECT` — anything containing `INSERT`, `UPDATE`,
`DELETE`, `DROP`, multiple statements separated by `;`, etc. — pyfetch2csv
rejects it with an explanation instead of sending it to the database.

## Exporting results

After a successful query, click **Export...** and choose a filename ending
in `.csv`, `.xlsx`, or `.duckdb`. The full result set (not just the
preview) is written to the file.

For a `.duckdb` export, you'll be prompted for a table name (defaults to
`results`). The rows are written into that table in the DuckDB file,
replacing any existing table of the same name — the rest of the file, if
it already exists, is left untouched.

## Managing data sources from the GUI

**File → Manage data sources...** opens a dialog where you can:

- **Add** / **Edit** / **Remove** a datasource.
- **Set as default** — which datasource is pre-selected on next launch.
- **Load config file...** — switch to editing a different YAML file.
- **Save** / **Save As...** — write changes back to disk.

Adding or editing a datasource opens a form where you choose between a raw
**connection URL** or **connection parts** (driver, username, password,
host, port, database).
