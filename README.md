# TkDB — Tkinter Multi‑DB Manager


## Quick start
1. **Create a venv**
```bash
python -m venv .venv && source .venv/bin/activate # Windows: .venv\Scripts\activate
```
2. **Install deps**
```bash
pip install -r requirements.txt
```
3. **Install deps**
```bash
python app.py
```
## Features
- Multi‑engine architecture (PostgreSQL included; add MySQL/SQLite later)

- Login screen with engine dropdown → shows engine‑specific fields

- Main view: Navigation tree (databases → tables → columns)

- Right‑click table: View Rows | Open Query Editor | Show Table Definition

- Pagination, sort, and filter in data grid

## Security notes
- The free‑form WHERE filter is executed as raw SQL. Use parameterized queries in your org and restrict access as needed.

- Sorting uses whitelisted column names to avoid injection.

## Extend to new engines
- Create a `new db/<engine>.py` implementing `DatabaseAdapter` from `db/base.py`.

- Add the engine to `ENGINE_REGISTRY` in `ui/login.py`.

