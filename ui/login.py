import tkinter as tk
from tkinter import ttk, messagebox
from dataclasses import dataclass

from db.base import ConnectionParams, DatabaseAdapter
from db.postgres import PostgresAdapter
from .main import MainWindow

ENGINE_REGISTRY = {
    "PostgreSQL": PostgresAdapter,
    # Future: "MySQL": MySQLAdapter, "SQLite": SQLiteAdapter, etc.
}


@dataclass
class FieldDef:
    key: str
    label: str
    default: str = ""


POSTGRES_FIELDS = [
    FieldDef("host", "Host", "localhost"),
    FieldDef("port", "Port", "5432"),
    FieldDef("database", "Database", "postgres"),
    FieldDef("username", "Username", "postgres"),
    FieldDef("password", "Password", ""),
]

ENGINE_FIELDS = {
    "PostgreSQL": POSTGRES_FIELDS,
}


class LoginWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("TkDB — Login")
        self.root.geometry("520x360")
        self.root.minsize(480, 320)

        self.engine_var = tk.StringVar(value="PostgreSQL")
        self.entries: dict[str, tk.Entry] = {}

        container = ttk.Frame(self.root, padding=16)
        container.pack(fill=tk.BOTH, expand=True)

        # Engine selector
        row = ttk.Frame(container)
        row.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(row, text="Database Engine:").pack(side=tk.LEFT)
        engine_cb = ttk.Combobox(
            row,
            textvariable=self.engine_var,
            values=list(ENGINE_REGISTRY.keys()),
            state="readonly",
        )
        engine_cb.pack(side=tk.LEFT, padx=8)
        engine_cb.bind("<<ComboboxSelected>>", lambda e: self._render_fields(container))

        self.fields_frame = ttk.LabelFrame(container, text="Connection Details")
        self.fields_frame.pack(fill=tk.BOTH, expand=True)

        self._render_fields(container)

        # Buttons
        btns = ttk.Frame(container)
        btns.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(btns, text="Connect", command=self._on_connect).pack(side=tk.RIGHT)

    def _render_fields(self, container):
        for w in self.fields_frame.winfo_children():
            w.destroy()
        self.entries.clear()
        engine = self.engine_var.get()
        for i, f in enumerate(ENGINE_FIELDS[engine]):
            ttk.Label(self.fields_frame, text=f.label).grid(
                row=i, column=0, sticky=tk.W, padx=8, pady=6
            )
            ent = ttk.Entry(self.fields_frame, show="*" if f.key == "password" else "")
            ent.insert(0, f.default)
            ent.grid(row=i, column=1, sticky=tk.EW, padx=8, pady=6)
            self.fields_frame.grid_columnconfigure(1, weight=1)
            self.entries[f.key] = ent

    def _on_connect(self):
        engine = self.engine_var.get()
        adapter_cls = ENGINE_REGISTRY[engine]
        adapter: DatabaseAdapter = adapter_cls()
        try:
            params = ConnectionParams(
                host=self.entries["host"].get(),
                port=int(self.entries["port"].get()),
                database=self.entries["database"].get(),
                username=self.entries["username"].get(),
                password=self.entries["password"].get(),
            )
            adapter.connect(params)
        except Exception as e:
            messagebox.showerror("Connection failed", str(e))
            return

        # Open main window and close login
        self.root.destroy()
        MainWindow(adapter, params).run()

    def run(self):
        self.root.mainloop()
