import tkinter as tk
from tkinter import ttk, messagebox
from typing import List

from db.base import DatabaseAdapter

PAGE_SIZES = [50, 100, 250, 500]


class TableTab:
    def __init__(
        self,
        notebook: ttk.Notebook,
        adapter: DatabaseAdapter,
        database: str,
        schema: str,
        table: str,
        mode: str = "rows",
    ):
        self.nb = notebook
        self.adapter = adapter
        self.database = database
        self.schema = schema
        self.table = table
        self.mode = mode  # "rows" or "definition"

        self.frame = ttk.Frame(self.nb)
        if self.mode == "rows":
            self._build_rows_ui()
            self._load_page()
        else:
            self._build_definition_ui()
            self._load_definition()

    # ---------- Rows UI ----------
    def _build_rows_ui(self):
        toolbar = ttk.Frame(self.frame)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Filter (WHERE):").pack(side=tk.LEFT, padx=(8, 4))
        self.filter_var = tk.StringVar()
        ttk.Entry(toolbar, textvariable=self.filter_var, width=40).pack(side=tk.LEFT)

        ttk.Label(toolbar, text="Order by:").pack(side=tk.LEFT, padx=(8, 4))
        self.order_var = tk.StringVar()
        self.order_dir = tk.StringVar(value="ASC")
        self.order_cb = ttk.Combobox(
            toolbar, textvariable=self.order_var, values=[], width=20, state="readonly"
        )
        self.order_cb.pack(side=tk.LEFT)
        ttk.Combobox(
            toolbar,
            textvariable=self.order_dir,
            values=["ASC", "DESC"],
            width=6,
            state="readonly",
        ).pack(side=tk.LEFT, padx=(4, 0))

        ttk.Label(toolbar, text="Page size:").pack(side=tk.LEFT, padx=(8, 4))
        self.page_size = tk.IntVar(value=100)
        ttk.Combobox(
            toolbar,
            textvariable=self.page_size,
            values=PAGE_SIZES,
            width=6,
            state="readonly",
        ).pack(side=tk.LEFT)

        ttk.Button(toolbar, text="Apply", command=self._apply).pack(
            side=tk.LEFT, padx=8
        )

        # Tree grid
        self.grid = ttk.Treeview(self.frame, show="headings")
        self.grid.pack(fill=tk.BOTH, expand=True, pady=8)

        # Pager
        pager = ttk.Frame(self.frame)
        pager.pack(fill=tk.X, pady=(0, 8))
        self.prev_btn = ttk.Button(pager, text="◀ Prev", command=self._prev)
        self.next_btn = ttk.Button(pager, text="Next ▶", command=self._next)
        self.pos_lbl = ttk.Label(pager, text="")

        self.prev_btn.pack(side=tk.LEFT, padx=8)
        self.next_btn.pack(side=tk.LEFT)
        self.pos_lbl.pack(side=tk.RIGHT, padx=8)

        self.page = 0
        self.total = 0
        self.columns: List[str] = []

    def _render_grid(self, columns: List[str], rows):
        self.grid.delete(*self.grid.get_children(""))
        self.grid["columns"] = columns
        for c in columns:
            self.grid.heading(c, text=c)
            self.grid.column(c, anchor=tk.W, stretch=True, width=max(80, len(c) * 8))
        for r in rows:
            self.grid.insert("", tk.END, values=list(r))

        # update order_by options
        self.order_cb["values"] = columns
        if not self.order_var.get() and columns:
            self.order_var.set(columns[0])

    def _offset(self):
        return self.page * self.page_size.get()

    def _load_page(self):
        try:
            cols, rows, total = self.adapter.fetch_rows(
                database=self.database,
                schema=self.schema,
                table=self.table,
                where_clause=self.filter_var.get() or None,
                order_by=self.order_var.get() or None,
                order_dir=self.order_dir.get(),
                limit=self.page_size.get(),
                offset=self._offset(),
            )
            self.columns = cols
            self.total = total
            self._render_grid(cols, rows)
            start = self._offset() + 1 if total else 0
            end = min(self._offset() + self.page_size.get(), total)
            self.pos_lbl.config(text=f"Showing {start}-{end} of {total}")
            self.prev_btn.config(state=tk.NORMAL if self.page > 0 else tk.DISABLED)
            self.next_btn.config(state=tk.NORMAL if end < total else tk.DISABLED)
        except Exception as e:
            messagebox.showerror("Error loading rows", str(e))

    def _apply(self):
        self.page = 0
        self._load_page()

    def _prev(self):
        if self.page > 0:
            self.page -= 1
            self._load_page()

    def _next(self):
        if (self.page + 1) * self.page_size.get() < self.total:
            self.page += 1
            self._load_page()

    # ---------- Definition UI ----------
    def _build_definition_ui(self):
        self.text = tk.Text(self.frame, wrap=tk.NONE, height=20)
        self.text.pack(fill=tk.BOTH, expand=True)
        self.text.config(state=tk.DISABLED)

    def _load_definition(self):
        try:
            meta = self.adapter.get_table_definition(
                self.database, self.schema, self.table
            )
            lines = []
            lines.append(f"Table: {meta['schema']}.{meta['table']}\n")
            lines.append("Columns:\n")
            for c in meta["columns"]:
                lines.append(
                    f"  - {c['name']} {c['type']} {'NULL' if c['nullable'] == 'YES' else 'NOT NULL'}"
                    + (f" DEFAULT {c['default']}" if c["default"] else "")
                )
            lines.append(
                "\nPrimary key: " + (", ".join(meta["primary_key"]) or "<none>")
            )
            lines.append("\nForeign keys:")
            if meta["foreign_keys"]:
                for fk in meta["foreign_keys"]:
                    lines.append(
                        f"  - {fk['column']} → {fk['ref_schema']}.{fk['ref_table']}({fk['ref_column']})"
                    )
            else:
                lines.append("  <none>")
            text = "\n".join(lines)
            self.text.config(state=tk.NORMAL)
            self.text.delete("1.0", tk.END)
            self.text.insert("1.0", text)
            self.text.config(state=tk.DISABLED)
        except Exception as e:
            messagebox.showerror("Error", str(e))
