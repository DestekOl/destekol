from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def add(conn: Connection, **values) -> None:
    db.insert(conn, "notifications", **values)


def has_unread(conn: Connection, user_id: int, kind: str, target_id: int) -> bool:
    return db.scalar(conn, "SELECT 1 FROM notifications WHERE user_id = ? AND kind = ? AND target_id = ?"
                           " AND read_at IS NULL", user_id, kind, target_id) is not None


def inbox(conn: Connection, user_id: int, unread_only: bool, limit: int) -> list[db.Row]:
    condition = "AND read_at IS NULL" if unread_only else ""
    return db.many(conn, f"SELECT * FROM notifications WHERE user_id = ? {condition} ORDER BY id DESC LIMIT ?",
                   user_id, limit)


def unread_count(conn: Connection, user_id: int) -> int:
    return db.scalar(conn, "SELECT count(*) FROM notifications WHERE user_id = ? AND read_at IS NULL", user_id)


def mark_read(conn: Connection, user_id: int, notification_id: int, now: str) -> bool:
    """True when the notification exists and belongs to the user; keeps the first read time."""
    return conn.execute("UPDATE notifications SET read_at = coalesce(read_at, ?) WHERE id = ? AND user_id = ?",
                        (now, notification_id, user_id)).rowcount > 0


def mark_all_read(conn: Connection, user_id: int, now: str) -> None:
    conn.execute("UPDATE notifications SET read_at = ? WHERE user_id = ? AND read_at IS NULL", (now, user_id))


def delete_all(conn: Connection, user_id: int) -> None:
    conn.execute("DELETE FROM notifications WHERE user_id = ?", (user_id,))
