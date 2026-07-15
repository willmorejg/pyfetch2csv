"""Modal dialog for creating/editing a single DataSourceConfig entry."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from pyfetch2csv.config import DataSourceConfig

_COMMON_DRIVERS = [
    "postgresql+psycopg2",
    "mysql+pymysql",
    "mssql+pyodbc",
    "sqlite",
    "oracle+oracledb",
]


class DataSourceDialog(tk.Toplevel):
    """Collects fields for a DataSourceConfig, either as raw URL or parts."""

    def __init__(self, parent: tk.Tk | tk.Toplevel, existing: DataSourceConfig | None = None):
        super().__init__(parent)
        self.title("Edit Data Source" if existing else "New Data Source")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.result: DataSourceConfig | None = None
        self._existing_name = existing.name if existing else None

        self._build_form(existing)
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

    def _build_form(self, existing: DataSourceConfig | None) -> None:
        frame = ttk.Frame(self)
        frame.grid(row=0, column=0, sticky="nsew")

        self.name_var = tk.StringVar(value=existing.name if existing else "")
        self.mode_var = tk.StringVar(value="url" if (existing and existing.url) else "parts")
        self.url_var = tk.StringVar(value=(existing.url if existing else "") or "")
        self.driver_var = tk.StringVar(value=(existing.drivername if existing else "") or "")
        self.username_var = tk.StringVar(value=(existing.username if existing else "") or "")
        self.password_var = tk.StringVar(value=(existing.password if existing else "") or "")
        self.host_var = tk.StringVar(value=(existing.host if existing else "") or "")
        self.port_var = tk.StringVar(value=str(existing.port) if existing and existing.port else "")
        self.database_var = tk.StringVar(value=(existing.database if existing else "") or "")

        row = 0
        ttk.Label(frame, text="Name:").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        name_entry = ttk.Entry(frame, textvariable=self.name_var, width=32)
        name_entry.grid(row=row, column=1, columnspan=2, sticky="we", padx=8, pady=4)
        if existing:
            name_entry.configure(state="disabled")
        row += 1

        ttk.Radiobutton(
            frame,
            text="Connection URL",
            variable=self.mode_var,
            value="url",
            command=self._sync_mode,
        ).grid(row=row, column=0, sticky="w", padx=8, pady=4)
        ttk.Radiobutton(
            frame,
            text="Connection parts",
            variable=self.mode_var,
            value="parts",
            command=self._sync_mode,
        ).grid(row=row, column=1, sticky="w", padx=8, pady=4)
        row += 1

        ttk.Label(frame, text="URL:").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.url_entry = ttk.Entry(frame, textvariable=self.url_var, width=40)
        self.url_entry.grid(row=row, column=1, columnspan=2, sticky="we", padx=8, pady=4)
        row += 1

        ttk.Label(frame, text="Driver:").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.driver_combo = ttk.Combobox(
            frame, textvariable=self.driver_var, values=_COMMON_DRIVERS, width=28
        )
        self.driver_combo.grid(row=row, column=1, columnspan=2, sticky="we", padx=8, pady=4)
        row += 1

        ttk.Label(frame, text="Username:").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.username_entry = ttk.Entry(frame, textvariable=self.username_var, width=28)
        self.username_entry.grid(row=row, column=1, columnspan=2, sticky="we", padx=8, pady=4)
        row += 1

        ttk.Label(frame, text="Password:").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.password_entry = ttk.Entry(frame, textvariable=self.password_var, show="*", width=28)
        self.password_entry.grid(row=row, column=1, columnspan=2, sticky="we", padx=8, pady=4)
        row += 1

        ttk.Label(frame, text="Host:").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.host_entry = ttk.Entry(frame, textvariable=self.host_var, width=28)
        self.host_entry.grid(row=row, column=1, columnspan=2, sticky="we", padx=8, pady=4)
        row += 1

        ttk.Label(frame, text="Port:").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.port_entry = ttk.Entry(frame, textvariable=self.port_var, width=10)
        self.port_entry.grid(row=row, column=1, sticky="w", padx=8, pady=4)
        row += 1

        ttk.Label(frame, text="Database:").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.database_entry = ttk.Entry(frame, textvariable=self.database_var, width=28)
        self.database_entry.grid(row=row, column=1, columnspan=2, sticky="we", padx=8, pady=4)
        row += 1

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=row, column=0, columnspan=3, sticky="e", padx=8, pady=4)
        ttk.Button(btn_frame, text="Cancel", command=self._on_cancel).pack(side="right", padx=4)
        ttk.Button(btn_frame, text="Save", command=self._on_save).pack(side="right", padx=4)

        self._sync_mode()

    def _sync_mode(self) -> None:
        url_mode = self.mode_var.get() == "url"
        self.url_entry.configure(state="normal" if url_mode else "disabled")
        state = "disabled" if url_mode else "normal"
        for widget in (
            self.driver_combo,
            self.username_entry,
            self.password_entry,
            self.host_entry,
            self.port_entry,
            self.database_entry,
        ):
            widget.configure(state=state)

    def _on_save(self) -> None:
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror("Missing name", "Please enter a datasource name.", parent=self)
            return

        port_val: int | None = None
        if self.port_var.get().strip():
            try:
                port_val = int(self.port_var.get().strip())
            except ValueError:
                messagebox.showerror("Invalid port", "Port must be a number.", parent=self)
                return

        if self.mode_var.get() == "url":
            if not self.url_var.get().strip():
                messagebox.showerror("Missing URL", "Please enter a connection URL.", parent=self)
                return
            self.result = DataSourceConfig(name=name, url=self.url_var.get().strip())
        else:
            if not self.driver_var.get().strip():
                messagebox.showerror("Missing driver", "Please choose a driver.", parent=self)
                return
            self.result = DataSourceConfig(
                name=name,
                drivername=self.driver_var.get().strip(),
                username=self.username_var.get().strip() or None,
                password=self.password_var.get() or None,
                host=self.host_var.get().strip() or None,
                port=port_val,
                database=self.database_var.get().strip() or None,
            )
        self.destroy()

    def _on_cancel(self) -> None:
        self.result = None
        self.destroy()
