import tkinter as tk
from tkinter import ttk
from typing import Optional

from db.base import DatabaseAdapter, ConnectionParams
from .tree import NavTree
from .table_view import TableTab
from .query_editor import QueryEditorTab


class MainWindow:
    def __init__(self, adapter: DatabaseAdapter, params: ConnectionParams):
        self.adapter = adapter
        self.params = params

        self.root = tk.Tk()
        self.root.title(f"TkDB — {adapter.engine_name}")
        self.root.geometry("1100x720")

        self._build_ui()

    def _build_ui(self):
        # Menubar
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New Query", command=self._new_query_tab)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        menubar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menubar)

        # Paned layout
        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Left: tree
        left = ttk.Frame(paned, width=300)
        paned.add(left, weight=0)

        self.tree = NavTree(left, self.adapter)
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind_open_table(self._open_table_context)
        self.tree.bind_open_query(self._new_query_tab_for_db)
        self.tree.bind_show_definition(self._open_definition_tab)

        # Right: notebook
        self.nb = ttk.Notebook(paned)
        paned.add(self.nb, weight=1)

        # Status bar
        self.status = tk.StringVar(value="Ready")
        ttk.Label(self.root, textvariable=self.status, anchor=tk.W).pack(
            fill=tk.X, side=tk.BOTTOM
        )

    # Callbacks from tree
    def _open_table_context(self, database: str, schema: str, table: str):
        tab = TableTab(self.nb, self.adapter, database, schema, table)
        self.nb.add(tab.frame, text=f"{schema}.{table}")
        self.nb.select(tab.frame)

    def _open_definition_tab(self, database: str, schema: str, table: str):
        tab = TableTab(
            self.nb, self.adapter, database, schema, table, mode="definition"
        )
        self.nb.add(tab.frame, text=f"DEF {schema}.{table}")
        self.nb.select(tab.frame)

    def _new_query_tab(self):
        tab = QueryEditorTab(self.nb, self.adapter, default_db=None)
        self.nb.add(tab.frame, text="Query")
        self.nb.select(tab.frame)

    def _new_query_tab_for_db(self, database: str):
        tab = QueryEditorTab(self.nb, self.adapter, default_db=database)
        self.nb.add(tab.frame, text=f"Query @ {database}")
        self.nb.select(tab.frame)

    def run(self):
        self.root.mainloop()
