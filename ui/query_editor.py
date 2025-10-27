import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional

from db.base import DatabaseAdapter


class QueryEditorTab:
    def __init__(
        self,
        notebook: ttk.Notebook,
        adapter: DatabaseAdapter,
        default_db: Optional[str],
    ):
        self.nb = notebook
        self.adapter = adapter
        self.database = tk.StringVar(value=default_db or "")

        self.frame = ttk.Frame(self.nb)
        self._build()

    def _build(self):
        top = ttk.Frame(self.frame)
        top.pack(fill=tk.X)
        ttk.Label(top, text="Database:").pack(side=tk.LEFT, padx=(8, 4))
        dbs = [""] + self.adapter.list_databases()
        self.db_cb = ttk.Combobox(
            top, textvariable=self.database, values=dbs, width=30, state="readonly"
        )
        self.db_cb.pack(side=tk.LEFT)

        ttk.Button(top, text="Run (Ctrl+Enter)", command=self._run).pack(
            side=tk.RIGHT, padx=8
        )

        self.sql_txt = tk.Text(self.frame, wrap=tk.NONE, height=10)
        self.sql_txt.pack(fill=tk.BOTH, expand=True, pady=8)
        self.sql_txt.bind("<Control-Return>", lambda e: (self._run(), "break"))

        # Results grid
        self.grid = ttk.Treeview(self.frame, show="headings")
        self.grid.pack(fill=tk.BOTH, expand=True)

    def _render(self, columns, rows):
        self.grid.delete(*self.grid.get_children(""))
        if not columns:
            return
        self.grid["columns"] = columns
        for c in columns:
            self.grid.heading(c, text=c)
            self.grid.column(c, anchor=tk.W, stretch=True, width=max(80, len(c) * 8))
        for r in rows:
            self.grid.insert("", tk.END, values=list(r))

    def _run(self):
        db = self.database.get()
        if not db:
            messagebox.showwarning(
                "Choose database", "Select a database to run the query against."
            )
            return
        sql = self.sql_txt.get("1.0", tk.END).strip()
        if not sql:
            return
        try:
            cols, rows = self.adapter.run_query(db, sql)
            if cols is None:
                messagebox.showinfo("Done", "Query executed successfully.")
                self._render([], [])
            else:
                self._render(cols, rows)
        except Exception as e:
            messagebox.showerror("Query error", str(e))
