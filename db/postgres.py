from typing import Any, Dict, List, Optional, Sequence, Tuple
from dataclasses import dataclass
import psycopg2
from psycopg2 import sql
from psycopg2.extensions import connection as PGConnection

from .base import ConnectionParams, DatabaseAdapter


@dataclass
class _PGState:
    server_conn: PGConnection  # connected to a maintenance DB (usually 'postgres')
    active_db: Optional[str] = None


class PostgresAdapter(DatabaseAdapter):
    engine_name = "PostgreSQL"

    def __init__(self):
        self._state: Optional[_PGState] = None
        self._params: Optional[ConnectionParams] = None

    def connect(self, params: ConnectionParams):
        self._params = params
        # Connect to a maintenance DB to enumerate databases
        maint_db = params.database or "postgres"
        self._state = _PGState(
            server_conn=psycopg2.connect(
                host=params.host,
                port=params.port,
                dbname=maint_db,
                user=params.username,
                password=params.password,
            ),
            active_db=maint_db,
        )

    def _ensure(self):
        if not self._state:
            raise RuntimeError("Not connected")

    def close(self):
        if self._state:
            self._state.server_conn.close()
            self._state = None

    def _connect_db(self, database: str) -> PGConnection:
        assert self._params
        return psycopg2.connect(
            host=self._params.host,
            port=self._params.port,
            dbname=database,
            user=self._params.username,
            password=self._params.password,
        )

    def list_databases(self) -> List[str]:
        self._ensure()
        with self._state.server_conn.cursor() as cur:
            cur.execute(
                """
                SELECT datname
                FROM pg_database
                WHERE datistemplate = false
                ORDER BY datname
                """
            )
            return [r[0] for r in cur.fetchall()]

    def list_tables(self, database: str) -> List[Tuple[str, str]]:
        with self._connect_db(database) as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_type='BASE TABLE'
                  AND table_schema NOT IN ('pg_catalog','information_schema')
                ORDER BY table_schema, table_name
                """
            )
            return [(r[0], r[1]) for r in cur.fetchall()]

    def list_columns(
        self, database: str, schema: str, table: str
    ) -> List[Tuple[str, str, str]]:
        with self._connect_db(database) as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
                """,
                (schema, table),
            )
            return [(r[0], r[1], r[2]) for r in cur.fetchall()]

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
        with self._connect_db(database) as conn, conn.cursor() as cur:
            # Fetch column names if not provided
            if not columns:
                cur.execute(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema=%s AND table_name=%s
                    ORDER BY ordinal_position
                    """,
                    (schema, table),
                )
                columns = [r[0] for r in cur.fetchall()]

            # Build query safely using identifiers
            base = sql.SQL("SELECT {cols} FROM {schema}.{table}").format(
                cols=sql.SQL(", ").join(map(sql.Identifier, columns)),
                schema=sql.Identifier(schema),
                table=sql.Identifier(table),
            )
            where_sql = sql.SQL("")
            if where_clause:
                # NOTE: free‑form WHERE is injected as text by design; warn in UI.
                where_sql = sql.SQL(" WHERE ") + sql.SQL(where_clause)

            order_sql = sql.SQL("")
            if order_by:
                # whitelist order_by against columns
                if order_by not in columns:
                    raise ValueError("Invalid order_by column")
                direction = (
                    sql.SQL("DESC") if order_dir.upper() == "DESC" else sql.SQL("ASC")
                )
                order_sql = (
                    sql.SQL(" ORDER BY ")
                    + sql.Identifier(order_by)
                    + sql.SQL(" ")
                    + direction
                )

            pag_sql = sql.SQL(" LIMIT %s OFFSET %s")
            q = base + where_sql + order_sql + pag_sql
            cur.execute(q, (limit, offset))
            rows = cur.fetchall()

            # total count
            count_q = base + where_sql
            cur.execute(sql.SQL("SELECT COUNT(*) FROM (") + count_q + sql.SQL(") t"))
            total = cur.fetchone()[0]

            return list(columns), rows, total

    def get_table_definition(
        self, database: str, schema: str, table: str
    ) -> Dict[str, Any]:
        with self._connect_db(database) as conn, conn.cursor() as cur:
            # Columns
            cur.execute(
                """
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_schema=%s AND table_name=%s
                ORDER BY ordinal_position
                """,
                (schema, table),
            )
            columns = [
                {
                    "name": r[0],
                    "type": r[1],
                    "nullable": r[2],
                    "default": r[3],
                }
                for r in cur.fetchall()
            ]

            # Primary key
            cur.execute(
                """
                SELECT kcu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                WHERE tc.constraint_type = 'PRIMARY KEY'
                  AND tc.table_schema = %s AND tc.table_name = %s
                ORDER BY kcu.ordinal_position
                """,
                (schema, table),
            )
            primary_key = [r[0] for r in cur.fetchall()]

            # Foreign keys
            cur.execute(
                """
                SELECT
                  kcu.column_name,
                  ccu.table_schema AS foreign_table_schema,
                  ccu.table_name   AS foreign_table_name,
                  ccu.column_name  AS foreign_column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                  ON ccu.constraint_name = tc.constraint_name
                 AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                  AND tc.table_schema = %s AND tc.table_name = %s
                ORDER BY kcu.ordinal_position
                """,
                (schema, table),
            )
            foreign_keys = [
                {
                    "column": r[0],
                    "ref_schema": r[1],
                    "ref_table": r[2],
                    "ref_column": r[3],
                }
                for r in cur.fetchall()
            ]

            return {
                "schema": schema,
                "table": table,
                "columns": columns,
                "primary_key": primary_key,
                "foreign_keys": foreign_keys,
            }

    def run_query(
        self, database: str, sql_text: str, params: Optional[Sequence[Any]] = None
    ):
        with self._connect_db(database) as conn, conn.cursor() as cur:
            cur.execute(sql_text, params or ())
            try:
                rows = cur.fetchall()
                colnames = [desc[0] for desc in cur.description]
                return colnames, rows
            except psycopg2.ProgrammingError:
                # e.g., DDL/DML without result set
                conn.commit()
                return None, None
