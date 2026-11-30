from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def last_created_at(conn: Connection, user_id: int, channel: str) -> str | None:
    return db.scalar(conn, "SELECT max(created_at) FROM verification_codes WHERE user_id = ? AND channel = ?",
                     user_id, channel)


def active(conn: Connection, user_id: int, channel: str) -> db.Row | None:
    return db.one(conn, "SELECT * FROM verification_codes WHERE user_id = ? AND channel = ? AND consumed_at IS NULL"
                        " ORDER BY id DESC LIMIT 1", user_id, channel)


def consume_all(conn: Connection, user_id: int, channel: str, now: str) -> None:
    conn.execute("UPDATE verification_codes SET consumed_at = ? WHERE user_id = ? AND channel = ?"
                 " AND consumed_at IS NULL", (now, user_id, channel))


def create(conn: Connection, **values) -> int:
    return db.insert(conn, "verification_codes", **values)


def add_attempt(conn: Connection, code_id: int) -> None:
    conn.execute("UPDATE verification_codes SET attempts = attempts + 1 WHERE id = ?", (code_id,))


def delete_for_user(conn: Connection, user_id: int) -> None:
    conn.execute("DELETE FROM verification_codes WHERE user_id = ?", (user_id,))
