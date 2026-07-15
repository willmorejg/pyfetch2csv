# Development

## Setup

```bash
uv sync --group dev --group docs
```

## Tests

```bash
uv run pytest
```

Tests cover SQL validation (`test_db.py`), config load/save round-tripping
(`test_config.py`), CSV/Excel/DuckDB export (`test_export.py`), and an end-to-end
run against an in-memory SQLite database (`test_integration_sqlite.py`).
GUI modules are not covered by automated tests since they require a
display; they were exercised manually via a headless (Xvfb) smoke test
during development. The GUI is plain Tkinter/ttk with no
platform-specific code, and Tkinter itself ships out of the box with
`uv`'s managed Python on Windows and macOS (and usually on Linux too —
see the README's Tkinter note for the system-Python edge case).

## Linting & formatting

```bash
uv run ruff check .
uv run ruff format .
```

## Type checking

```bash
uv run ty check
```

## Documentation

```bash
uv run mkdocs serve   # live-reloading local preview
uv run mkdocs build   # static site in ./site
```

## Project layout

```text
src/pyfetch2csv/
  app.py                       # CLI entrypoint
  config.py                    # DataSourceConfig / AppConfig, YAML I/O
  db.py                        # SELECT-only validation + query execution
  export.py                    # CSV/Excel/DuckDB export
  logging_config.py            # loguru sinks
  paths.py                     # platform config/log directories
  gui/
    main_window.py             # main Tk window
    datasource_dialog.py       # add/edit one datasource
    manage_datasources_dialog.py  # list/manage all datasources + file I/O
tests/
docs/
```
