"""Main application window: datasource picker, SQL editor, results grid,
and export controls."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, simpledialog, ttk

import pandas as pd
from loguru import logger
from sqlalchemy import Engine

from pyfetch2csv.config import AppConfig, ConfigError, load_config
from pyfetch2csv.db import (
    MissingDriverError,
    NotASelectError,
    QueryExecutionError,
    install_driver_package,
    make_engine,
    run_query,
)
from pyfetch2csv.export import DEFAULT_TABLE_NAME, ExportError, export_dataframe
from pyfetch2csv.gui.manage_datasources_dialog import ManageDataSourcesDialog

_PREVIEW_ROW_LIMIT = 500


class MainWindow(tk.Tk):
    def __init__(self, config_path: str | None = None):
        super().__init__()
        self.title("pyfetch2csv")
        self.geometry("960x640")
        self.minsize(720, 480)

        self.cfg: AppConfig = load_config(config_path)
        self._engine_cache: dict[str, Engine] = {}
        self._last_result_df: pd.DataFrame | None = None

        self._build_menu()
        self._build_layout()
        self._refresh_datasource_list()

    # ---------------------------------------------------------------- menu
    def _build_menu(self) -> None:
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(label="Open config file...", command=self._open_config_file)
        file_menu.add_command(label="Manage data sources...", command=self._open_manage_datasources)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        self.config(menu=menubar)

    # -------------------------------------------------------------- layout
    def _build_layout(self) -> None:
        root = ttk.Frame(self, padding=8)
        root.pack(fill="both", expand=True)

        # --- datasource row ---
        ds_row = ttk.Frame(root)
        ds_row.pack(fill="x")
        ttk.Label(ds_row, text="Data source:").pack(side="left")
        self.ds_var = tk.StringVar()
        self.ds_combo = ttk.Combobox(ds_row, textvariable=self.ds_var, state="readonly", width=30)
        self.ds_combo.pack(side="left", padx=6)
        ttk.Button(ds_row, text="Manage...", command=self._open_manage_datasources).pack(
            side="left"
        )

        # --- SQL editor ---
        ttk.Label(root, text="SQL (SELECT only):").pack(anchor="w", pady=(10, 2))
        self.sql_text = scrolledtext.ScrolledText(root, height=10, wrap="none", undo=True)
        self.sql_text.pack(fill="both", expand=False)
        self.sql_text.insert("1.0", "SELECT * FROM my_table LIMIT 100;")

        # --- action row ---
        action_row = ttk.Frame(root)
        action_row.pack(fill="x", pady=8)
        ttk.Button(action_row, text="Execute", command=self._execute).pack(side="left")
        self.export_button = ttk.Button(
            action_row, text="Export...", command=self._export, state="disabled"
        )
        self.export_button.pack(side="left", padx=6)
        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(action_row, textvariable=self.status_var).pack(side="left", padx=10)

        # --- results grid ---
        ttk.Label(root, text="Results preview:").pack(anchor="w")
        grid_frame = ttk.Frame(root)
        grid_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(grid_frame, show="headings")
        vsb = ttk.Scrollbar(grid_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(grid_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        grid_frame.rowconfigure(0, weight=1)
        grid_frame.columnconfigure(0, weight=1)

    # ------------------------------------------------------------- helpers
    def _refresh_datasource_list(self) -> None:
        names = self.cfg.names()
        self.ds_combo["values"] = names
        if names:
            self.ds_var.set(self.cfg.default or names[0])
        else:
            self.ds_var.set("")

    def _open_manage_datasources(self) -> None:
        dialog = ManageDataSourcesDialog(self, self.cfg)
        self.wait_window(dialog)
        if dialog.config_changed:
            self.cfg = dialog.cfg
            self._engine_cache.clear()
            self._refresh_datasource_list()

    def _open_config_file(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("YAML files", "*.yaml *.yml"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            self.cfg = load_config(path)
            self._engine_cache.clear()
            self._refresh_datasource_list()
            self.status_var.set(f"Loaded config: {path}")
        except ConfigError as exc:
            messagebox.showerror("Config error", str(exc))

    def _get_engine(self) -> Engine | None:
        name = self.ds_var.get()
        if not name:
            messagebox.showwarning(
                "No data source", "Please configure and select a data source first."
            )
            return None
        if name not in self._engine_cache:
            try:
                ds = self.cfg.get(name)
                self._engine_cache[name] = make_engine(ds.to_sqlalchemy_url())
            except ConfigError as exc:
                messagebox.showerror("Config error", str(exc))
                return None
            except MissingDriverError as exc:
                if not self._offer_driver_install(exc):
                    return None
                try:
                    ds = self.cfg.get(name)
                    self._engine_cache[name] = make_engine(ds.to_sqlalchemy_url())
                except MissingDriverError as retry_exc:
                    messagebox.showerror("Driver still missing", str(retry_exc))
                    return None
        return self._engine_cache[name]

    def _offer_driver_install(self, exc: MissingDriverError) -> bool:
        """Prompt to install a missing DB-API driver. Returns True on success."""
        if not exc.pip_package:
            messagebox.showerror(
                "Driver not installed",
                f"{exc}\n\nThis driver isn't one this app can auto-install; "
                f"install the appropriate package for module '{exc.module_name}' "
                "yourself and restart the app.",
            )
            return False

        if not messagebox.askyesno(
            "Driver not installed",
            f"The '{exc.module_name}' database driver isn't installed.\n\n"
            f"Install '{exc.pip_package}' now? This requires internet access "
            "and only works for a normal (non-compiled) installation of this app.",
        ):
            return False

        self.status_var.set(f"Installing driver '{exc.pip_package}'...")
        self.update_idletasks()
        try:
            install_driver_package(exc.pip_package)
        except RuntimeError as install_exc:
            logger.exception("Driver install failed")
            messagebox.showerror("Install failed", str(install_exc))
            self.status_var.set("Driver install failed.")
            return False

        self.status_var.set(f"Installed '{exc.pip_package}'.")
        return True

    # ------------------------------------------------------------- actions
    def _execute(self) -> None:
        engine = self._get_engine()
        if engine is None:
            return

        sql = self.sql_text.get("1.0", "end")
        self.status_var.set("Running...")
        self.update_idletasks()

        try:
            result = run_query(engine, sql)
        except NotASelectError as exc:
            messagebox.showerror("Rejected: not a SELECT", str(exc))
            self.status_var.set("Rejected: not a SELECT statement.")
            return
        except QueryExecutionError as exc:
            messagebox.showerror("Query failed", str(exc))
            self.status_var.set("Query failed.")
            return

        self._last_result_df = result.dataframe
        self._populate_grid(result.dataframe)
        self.export_button.configure(state="normal" if result.row_count else "disabled")
        self.status_var.set(
            f"{result.row_count} row(s) in {result.duration_seconds:.3f}s"
            + (
                f" (showing first {_PREVIEW_ROW_LIMIT})"
                if result.row_count > _PREVIEW_ROW_LIMIT
                else ""
            )
        )

    def _populate_grid(self, df: pd.DataFrame) -> None:
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = list(df.columns)
        for col in df.columns:
            self.tree.heading(col, text=str(col))
            self.tree.column(col, width=120, stretch=True)

        for _, row in df.head(_PREVIEW_ROW_LIMIT).iterrows():
            values = ["" if pd.isna(v) else str(v) for v in row]
            self.tree.insert("", "end", values=values)

    def _export(self) -> None:
        if self._last_result_df is None or self._last_result_df.empty:
            messagebox.showinfo("Nothing to export", "Run a query first.")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[
                ("CSV files", "*.csv"),
                ("Excel files", "*.xlsx"),
                ("DuckDB files", "*.duckdb"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return

        table_name = DEFAULT_TABLE_NAME
        if Path(path).suffix.lower() in (".duckdb", ".db"):
            table_name = simpledialog.askstring(
                "Table name",
                "Table name to write in the DuckDB file:",
                initialvalue=DEFAULT_TABLE_NAME,
                parent=self,
            )
            if not table_name:
                return

        try:
            export_dataframe(self._last_result_df, path, table_name=table_name)
            self.status_var.set(f"Exported {len(self._last_result_df)} row(s) to {path}")
        except ExportError as exc:
            logger.exception("Export failed")
            messagebox.showerror("Export failed", str(exc))
