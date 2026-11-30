"""Thin helpers over sqlite3. Table and column names always come from code; values are always bound."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from api.config.messages import DB_CONSTRAINTS, DB_TRIGGER_PREFIX
from api.core.errors import AppError
from api.core.text import fold
from db.migrate import open_connection

Row = dict[str, Any]


def connect(path: Path) -> sqlite3.Connection:
    conn = open_connection(path)
    conn.create_function("fold", 1, fold, deterministic=True)
    return conn


def _translate(exc: sqlite3.IntegrityError) -> AppError | None:
    text = str(exc)
    if text.startswith(DB_TRIGGER_PREFIX):
        return AppError(text[len(DB_TRIGGER_PREFIX):], 409)
    key = DB_CONSTRAINTS.get(text)
    return AppError(key, 409) if key else None


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[None]:
    """All or nothing. IMMEDIATE takes the write lock first, so what we read here cannot change under us.

    A nested call joins the outer transaction: services can call each other and still commit once.
    """
    if conn.in_transaction:
        yield
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
        conn.execute("COMMIT")
    except sqlite3.IntegrityError as exc:
        conn.execute("ROLLBACK")
        translated = _translate(exc)
        if translated is None:
            raise
        raise translated from exc
    except BaseException:
        conn.execute("ROLLBACK")
        raise


def one(conn: sqlite3.Connection, sql: str, *params: Any) -> Row | None:
    row = conn.execute(sql, params).fetchone()
    return dict(row) if row else None


def many(conn: sqlite3.Connection, sql: str, *params: Any) -> list[Row]:
    return [dict(row) for row in conn.execute(sql, params)]


def scalar(conn: sqlite3.Connection, sql: str, *params: Any) -> Any:
    row = conn.execute(sql, params).fetchone()
    return row[0] if row else None


def insert(conn: sqlite3.Connection, table: str, **values: Any) -> int:
    columns = ", ".join(values)
    marks = ", ".join("?" * len(values))
    return conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(values.values())).lastrowid


def update(conn: sqlite3.Connection, table: str, row_id: int, *, key: str = "id", **values: Any) -> None:
    if not values:
        return
    assignments = ", ".join(f"{column} = ?" for column in values)
    conn.execute(f"UPDATE {table} SET {assignments} WHERE {key} = ?", (*values.values(), row_id))


class Where:
    """Collects optional filters: `where.add("city = ?", city)` ignores the filter when city is None."""

    def __init__(self) -> None:
        self._parts: list[str] = []
        self.params: list[Any] = []

    def add(self, sql: str, *params: Any) -> "Where":
        if all(p is not None for p in params):
            self._parts.append(sql)
            self.params.extend(params)
        return self

    @property
    def sql(self) -> str:
        return "WHERE " + " AND ".join(self._parts) if self._parts else ""
