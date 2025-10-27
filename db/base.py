from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


@dataclass
class ConnectionParams:
    host: str
    port: int
    database: str
    username: str
    password: str


class DatabaseAdapter:
    """Abstract DB adapter interface. Implement per engine."""

    engine_name: str = "abstract"

    def connect(self, params: ConnectionParams):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError

    # Navigation API
    def list_databases(self) -> List[str]:
        raise NotImplementedError

    def list_tables(self, database: str) -> List[Tuple[str, str]]:
        """Return list of (schema, table)."""
        raise NotImplementedError

    def list_columns(
        self, database: str, schema: str, table: str
    ) -> List[Tuple[str, str, str]]:
        """Return list of (column_name, data_type, is_nullable)."""
        raise NotImplementedError

    # Data / metadata
    def fetch_rows(
        self,
        database: str,
        schema: str,
        table: str,
        columns: Optional[Sequence[str]] = None,
        where_clause: Optional[str] = None,
        order_by: Optional[str] = None,
        order_dir: str = "ASC",
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[str], List[Tuple[Any, ...]], int]:
        """Return (column_names, rows, total_count)."""
        raise NotImplementedError

    def get_table_definition(
        self, database: str, schema: str, table: str
    ) -> Dict[str, Any]:
        """Return columns, primary keys, foreign keys, indexes etc."""
        raise NotImplementedError

    def run_query(
        self, database: str, sql: str, params: Optional[Sequence[Any]] = None
    ) -> Tuple[Optional[List[str]], Optional[List[Tuple[Any, ...]]]]:
        """Run arbitrary SQL. Return (columns, rows) for SELECT; (None, None) otherwise."""
        raise NotImplementedError
