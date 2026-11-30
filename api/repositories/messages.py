from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def for_request(conn: Connection, request_id: int) -> list[db.Row]:
    return db.many(conn, "SELECT * FROM messages WHERE request_id = ? ORDER BY id", request_id)


def get(conn: Connection, message_id: int) -> db.Row:
    return db.one(conn, "SELECT * FROM messages WHERE id = ?", message_id)


def mark_read(conn: Connection, request_id: int, reader_id: int, now: str) -> None:
    conn.execute("UPDATE messages SET read_at = ? WHERE request_id = ? AND sender_id <> ? AND read_at IS NULL",
                 (now, request_id, reader_id))


def create(conn: Connection, request_id: int, sender_id: int, body: str) -> int:
    return db.insert(conn, "messages", request_id=request_id, sender_id=sender_id, body=body)


def unread_counts(conn: Connection, user_id: int, request_ids: list[int]) -> dict[int, int]:
    marks = ", ".join("?" * len(request_ids))
    rows = db.many(conn, f"SELECT request_id, count(*) AS n FROM messages WHERE request_id IN ({marks})"
                         " AND sender_id <> ? AND read_at IS NULL GROUP BY request_id", *request_ids, user_id)
    return {r["request_id"]: r["n"] for r in rows}
