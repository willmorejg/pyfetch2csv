# pyfetch2csv

A small desktop GUI for pasting a **SELECT** statement, running it against a
configured data source, and exporting the results to CSV, Excel, or DuckDB.

- Read-only by design: anything other than a single `SELECT` (optionally led
  by a `WITH` CTE) is rejected before it reaches the database.
- Data sources are configured either through the GUI or directly in a YAML
  file, and either can edit the same file.
- Any SQLAlchemy-supported database works, provided the matching driver
  package is installed (see below).

## Install

```bash
uv sync
```

> **Tkinter note:** the GUI is built on Tkinter (Python's standard-library
> GUI toolkit), which `uv` bundles automatically on **Windows** and
> **macOS** — nothing extra to install there. On **Linux**, `uv`'s managed
> Python usually includes it too, but if you're using your OS's system
> Python instead (e.g. via `--python /usr/bin/python3`) and hit
> `ModuleNotFoundError: No module named 'tkinter'`, install your
> distro's Tk package (e.g. `sudo apt install python3-tk` on
> Debian/Ubuntu).

Install a database driver matching what you connect to:

```bash
uv add "pyfetch2csv[postgres]"   # psycopg2
uv add "pyfetch2csv[mysql]"      # PyMySQL
uv add "pyfetch2csv[mssql]"      # pyodbc
# sqlite needs nothing extra; it's built into Python
```

### Or: install a driver on the fly, from the GUI

You don't have to pre-install a driver. If you connect to a datasource
whose driver (`psycopg2`, `pymysql`, `pyodbc`, `cx_Oracle`, `oracledb`)
isn't installed yet, the app detects the missing module, offers to
`uv pip install` it into the running environment right then, and retries
— no restart needed. This requires internet access and **only works for
a normal `uv`/venv install** — see the Nuitka caveat below.

## Run

```bash
uv run pyfetch2csv
# or, to use a specific config file:
uv run pyfetch2csv --config path/to/datasources.yaml
```

## Configuration file format

```yaml
default: my_postgres
datasources:
  my_postgres:
    drivername: postgresql+psycopg2
    username: jim
    password: ""
    host: localhost
    port: 5432
    database: analytics
  local_sqlite:
    url: sqlite:///C:/data/local.db
```

A datasource is defined either as connection **parts** (`drivername`,
`username`, `password`, `host`, `port`, `database`) or as a single raw
`url`. If both are present, `url` wins. The file lives at a standard
per-user config location by default (`~/.config/pyfetch2csv/datasources.yaml`
on Linux) but you can point at any file with `--config` or the "Manage data
sources" dialog's "Load config file..." / "Save As..." buttons.

## Building a standalone executable (Nuitka)

To ship a `.exe` that doesn't require Python installed on the target
machine:

```bash
uv add --group dev nuitka
uv run python -m nuitka --standalone --onefile --enable-plugin=tk-inter --enable-plugin=numpy --include-package=pyfetch2csv --windows-console-mode=disable --output-dir=dist --output-filename=pyfetch2csv.exe src/pyfetch2csv/app.py
```

Build on the target OS (Nuitka doesn't cross-compile).

**Important:** the runtime driver install feature above does *not* work in
a compiled build — there's no package environment to install into. Before
running the Nuitka build, `uv add` every driver group you want the
compiled app to support (e.g. `uv add "pyfetch2csv[postgres,mssql]"`), so
they get baked into the bundle.

## Development

```bash
uv sync --group dev --group docs
uv run pytest          # tests
uv run ruff check .     # lint
uv run ruff format .    # format
uv run ty check         # type check
uv run mkdocs serve     # local docs server
```
