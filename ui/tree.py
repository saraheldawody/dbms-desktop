import tkinter as tk
from tkinter import ttk, Menu
from typing import Callable

from db.base import DatabaseAdapter


class NavTree(ttk.Treeview):
    def __init__(self, parent, adapter: DatabaseAdapter):
        super().__init__(parent)
        self.adapter = adapter
        self.pack(fill=tk.BOTH, expand=True)

        # Columns hidden; we use only the tree column
        self["columns"] = ()
        self.heading("#0", text="Databases / Tables")

        # Root populate
        self._populate_databases()

        # Bind expand to lazy load
        self.bind("<<TreeviewOpen>>", self._on_open)

        # Context menu
        self.menu = Menu(self, tearoff=0)
        self.menu.add_command(label="View Rows", command=self._on_view_rows)
        self.menu.add_command(label="Open Query Editor", command=self._on_open_query)
        self.menu.add_command(
            label="Show Table Definition", command=self._on_show_definition
        )
        self.bind("<Button-3>", self._popup)

        # External callbacks
        self._cb_open_table: Callable[[str, str, str], None] | None = None
        self._cb_open_query: Callable[[str], None] | None = None
        self._cb_show_def: Callable[[str, str, str], None] | None = None

    def bind_open_table(self, cb):
        self._cb_open_table = cb

    def bind_open_query(self, cb):
        self._cb_open_query = cb

    def bind_show_definition(self, cb):
        self._cb_show_def = cb

    def _populate_databases(self):
        self.delete(*self.get_children(""))
        for db in self.adapter.list_databases():
            node = self.insert("", tk.END, iid=f"db::{db}", text=db, values=("db",))
            # placeholder child for lazy loading tables
            self.insert(node, tk.END, iid=f"db::{db}::loading", text="…")

    def _on_open(self, _evt):
        item = self.focus()
        if item.startswith("db::") and item.count("::") == 1:
            # expand database → load tables
            if self.exists(f"db::{item.split('::')[1]}::loading"):
                self.delete(f"db::{item.split('::')[1]}::loading")
                db = item.split("::")[1]
                for schema, table in self.adapter.list_tables(db):
                    tnode = self.insert(
                        item,
                        tk.END,
                        iid=f"tbl::{db}::{schema}::{table}",
                        text=f"{schema}.{table}",
                    )
                    self.insert(
                        tnode,
                        tk.END,
                        iid=f"tbl::{db}::{schema}::{table}::loading",
                        text="…",
                    )
        elif item.startswith("tbl::") and item.count("::") == 4:
            # expand table → load columns
            parts = item.split("::")
            db, schema, table = parts[1], parts[2], parts[3]
            loading_id = f"tbl::{db}::{schema}::{table}::loading"
            if self.exists(loading_id):
                self.delete(loading_id)
                for col, dtype, nullable in self.adapter.list_columns(
                    db, schema, table
                ):
                    self.insert(
                        item,
                        tk.END,
                        text=f"{col} : {dtype} ({'NULL' if nullable == 'YES' else 'NOT NULL'})",
                    )

    def _popup(self, event):
        # select the item under cursor
        iid = self.identify_row(event.y)
        if iid and iid.startswith("tbl::") and iid.count("::") >= 4:
            self.selection_set(iid)
            self.menu.tk_popup(event.x_root, event.y_root)

    def _on_view_rows(self):
        iid = self.selection()[0]
        db, schema, table = iid.split("::")[1:4]
        if self._cb_open_table:
            self._cb_open_table(db, schema, table)

    def _on_open_query(self):
        iid = self.selection()[0]
        db = iid.split("::")[1]
        if self._cb_open_query:
            self._cb_open_query(db)

    def _on_show_definition(self):
        iid = self.selection()[0]
        db, schema, table = iid.split("::")[1:4]
        if self._cb_show_def:
            self._cb_show_def(db, schema, table)
