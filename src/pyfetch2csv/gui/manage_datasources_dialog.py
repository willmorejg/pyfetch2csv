"""Modal dialog listing all datasources in the current config file, with
add / edit / remove / set-default actions and Save/Save As to YAML."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from loguru import logger

from pyfetch2csv.config import AppConfig, save_config
from pyfetch2csv.gui.datasource_dialog import DataSourceDialog


class ManageDataSourcesDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk | tk.Toplevel, cfg: AppConfig):
        super().__init__(parent)
        self.title("Manage Data Sources")
        self.geometry("420x360")
        self.transient(parent)
        self.grab_set()

        self.cfg = cfg
        self.config_changed = False

        self._build()
        self._refresh_list()

    def _build(self) -> None:
        top = ttk.Frame(self, padding=8)
        top.pack(fill="both", expand=True)

        ttk.Label(top, text=f"Config file: {self.cfg.path}").pack(anchor="w")

        self.listbox = tk.Listbox(top, height=10)
        self.listbox.pack(fill="both", expand=True, pady=6)
        self.listbox.bind("<Double-Button-1>", lambda _e: self._edit_selected())

        btns = ttk.Frame(top)
        btns.pack(fill="x")
        ttk.Button(btns, text="Add", command=self._add).pack(side="left", padx=2)
        ttk.Button(btns, text="Edit", command=self._edit_selected).pack(side="left", padx=2)
        ttk.Button(btns, text="Remove", command=self._remove_selected).pack(side="left", padx=2)
        ttk.Button(btns, text="Set as default", command=self._set_default).pack(side="left", padx=2)

        file_btns = ttk.Frame(top)
        file_btns.pack(fill="x", pady=(10, 0))
        ttk.Button(file_btns, text="Load config file...", command=self._load_other).pack(
            side="left", padx=2
        )
        ttk.Button(file_btns, text="Save", command=self._save).pack(side="right", padx=2)
        ttk.Button(file_btns, text="Save As...", command=self._save_as).pack(side="right", padx=2)

        ttk.Button(top, text="Close", command=self.destroy).pack(anchor="e", pady=(10, 0))

    def _refresh_list(self) -> None:
        self.listbox.delete(0, tk.END)
        for name in self.cfg.names():
            label = name + ("  (default)" if name == self.cfg.default else "")
            self.listbox.insert(tk.END, label)

    def _selected_name(self) -> str | None:
        sel = self.listbox.curselection()
        if not sel:
            return None
        names = self.cfg.names()
        return names[sel[0]]

    def _add(self) -> None:
        dialog = DataSourceDialog(self)
        self.wait_window(dialog)
        if dialog.result:
            if dialog.result.name in self.cfg.datasources:
                messagebox.showerror(
                    "Duplicate name", "A datasource with that name already exists.", parent=self
                )
                return
            self.cfg.upsert(dialog.result)
            self.config_changed = True
            self._refresh_list()

    def _edit_selected(self) -> None:
        name = self._selected_name()
        if not name:
            return
        existing = self.cfg.get(name)
        dialog = DataSourceDialog(self, existing=existing)
        self.wait_window(dialog)
        if dialog.result:
            self.cfg.upsert(dialog.result)
            self.config_changed = True
            self._refresh_list()

    def _remove_selected(self) -> None:
        name = self._selected_name()
        if not name:
            return
        if messagebox.askyesno("Confirm", f"Remove datasource '{name}'?", parent=self):
            self.cfg.remove(name)
            self.config_changed = True
            self._refresh_list()

    def _set_default(self) -> None:
        name = self._selected_name()
        if not name:
            return
        self.cfg.default = name
        self.config_changed = True
        self._refresh_list()

    def _save(self) -> None:
        try:
            save_config(self.cfg)
            self.config_changed = True
            messagebox.showinfo("Saved", f"Saved to {self.cfg.path}", parent=self)
        except OSError as exc:
            logger.exception("Failed saving config")
            messagebox.showerror("Save failed", str(exc), parent=self)

    def _save_as(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".yaml",
            filetypes=[("YAML files", "*.yaml *.yml"), ("All files", "*.*")],
            parent=self,
        )
        if not path:
            return
        try:
            save_config(self.cfg, path)
            self.cfg.path = Path(path)
            self.config_changed = True
            self._refresh_list()
        except OSError as exc:
            logger.exception("Failed saving config as new file")
            messagebox.showerror("Save failed", str(exc), parent=self)

    def _load_other(self) -> None:
        from pyfetch2csv.config import load_config

        path = filedialog.askopenfilename(
            filetypes=[("YAML files", "*.yaml *.yml"), ("All files", "*.*")],
            parent=self,
        )
        if not path:
            return
        try:
            self.cfg = load_config(Path(path))
            self.config_changed = True
            self._refresh_list()
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed loading config")
            messagebox.showerror("Load failed", str(exc), parent=self)
