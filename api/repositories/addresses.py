from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def get(conn: Connection, address_id: int) -> db.Row | None:
    return db.one(conn, "SELECT * FROM addresses WHERE id = ?", address_id)


def for_user(conn: Connection, user_id: int) -> list[db.Row]:
    return db.many(conn, "SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC, id", user_id)


def default(conn: Connection, user_id: int) -> db.Row | None:
    return db.one(conn, "SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC, id LIMIT 1", user_id)


def create(conn: Connection, **values) -> int:
    return db.insert(conn, "addresses", **values)


def update(conn: Connection, address_id: int, **values) -> None:
    db.update(conn, "addresses", address_id, **values)


def make_default(conn: Connection, user_id: int, address_id: int) -> None:
    # Two steps: the partial unique index allows one default at any moment.
    conn.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
    conn.execute("UPDATE addresses SET is_default = 1 WHERE id = ?", (address_id,))


def delete(conn: Connection, address_id: int) -> None:
    conn.execute("DELETE FROM addresses WHERE id = ?", (address_id,))


def delete_all(conn: Connection, user_id: int) -> None:
    conn.execute("DELETE FROM addresses WHERE user_id = ?", (user_id,))
