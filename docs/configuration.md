# Configuration

Data sources are stored in a YAML file. You can edit this file directly, or
manage it entirely from the GUI via **File → Manage data sources...**.

## File location

By default, pyfetch2csv looks for (and creates) its config at a
per-user config directory:

| Platform | Default path |
|---|---|
| Linux | `~/.config/pyfetch2csv/datasources.yaml` (or `$XDG_CONFIG_HOME`) |
| macOS | `~/.config/pyfetch2csv/datasources.yaml` |
| Windows | `%APPDATA%\pyfetch2csv\datasources.yaml` |

Override this with `--config /path/to/file.yaml` on the command line, or
load/save a different file from the "Manage data sources" dialog.

## File format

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
  warehouse:
    drivername: mssql+pyodbc
    username: svc_reports
    password: ""
    host: sqlserver.internal
    port: 1433
    database: warehouse
    query:
      driver: "ODBC Driver 18 for SQL Server"
      Encrypt: "yes"
  local_sqlite:
    url: sqlite:///C:/data/local.db
```

- `default` names the datasource pre-selected when the app starts.
- Each entry under `datasources` is either:
  - **Connection parts**: `drivername`, `username`, `password`, `host`,
    `port`, `database`, and an optional `query` mapping of extra
    driver-specific connection options (passed straight through to the
    SQLAlchemy URL's query string, as in the ODBC example above).
  - **A raw URL**: a single `url` key with a complete SQLAlchemy connection
    string. If both `url` and connection parts are present, `url` wins.

Passwords are stored in plain text in this file. Treat it like any other
credentials file: restrict its permissions, or leave `password` blank and
rely on the database driver's other auth mechanisms (e.g. Windows
Integrated Auth via `Trusted_Connection=yes` in `query`, or a `.pgpass`
file) where possible.

## Drivers

pyfetch2csv ships with SQLite support out of the box. For other databases,
install the matching optional dependency group:

```bash
uv add "pyfetch2csv[postgres]"   # psycopg2, for postgresql+psycopg2
uv add "pyfetch2csv[mysql]"      # PyMySQL, for mysql+pymysql
uv add "pyfetch2csv[mssql]"      # pyodbc, for mssql+pyodbc (also needs an
                                 # OS-level ODBC driver installed)
```

Any other SQLAlchemy-supported dialect works too — just install its driver
package and set `drivername` (or the `url` scheme) accordingly.

### Installing a driver at runtime instead

You don't have to install a driver ahead of time. When you try to connect
to a datasource whose driver module isn't importable, the app catches the
resulting `ModuleNotFoundError`, offers a "install `<package>` now?"
prompt, and — if you accept — runs `uv pip install` into the current
environment and retries the connection immediately, no restart required.

This is a genuinely hot, in-process install: it works because a normal
`uv sync` install has a real writable virtual environment behind it. It
does **not** work in a Nuitka-compiled `.exe`, which has no package
environment to install into at all — for that distribution path, install
every driver you want to support (via the `uv add "pyfetch2csv[...]"`
groups above) *before* running the Nuitka build, so the driver's compiled
extension gets baked into the bundle. See the README's "Building a
standalone executable" section.

## Recommended: use a read-only database role

pyfetch2csv enforces SELECT-only at the application layer, but the most
robust protection is a database user that simply *cannot* write. Where
possible, point `username`/`password` at a role with only `SELECT`
privileges on the relevant schemas.
