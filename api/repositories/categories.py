from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def all_rows(conn: Connection, include_inactive: bool) -> list[db.Row]:
    condition = "" if include_inactive else "WHERE active = 1"
    return db.many(conn, f"SELECT * FROM categories {condition} ORDER BY sort_order, id")


def get(conn: Connection, category_id: int) -> db.Row | None:
    return db.one(conn, "SELECT * FROM categories WHERE id = ?", category_id)


def by_code(conn: Connection, code: str) -> db.Row | None:
    return db.one(conn, "SELECT * FROM categories WHERE code = ?", code)


def create(conn: Connection, **values) -> int:
    return db.insert(conn, "categories", **values)


def update(conn: Connection, category_id: int, **values) -> None:
    db.update(conn, "categories", category_id, **values)
