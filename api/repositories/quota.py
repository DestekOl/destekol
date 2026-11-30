from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def window(conn: Connection, user_id: int, since: str) -> db.Row:
    return db.one(conn, "SELECT count(*) AS used, min(created_at) AS oldest FROM quota_uses"
                        " WHERE user_id = ? AND created_at > ?", user_id, since)


def add(conn: Connection, user_id: int, reason: str, ref_id: int) -> None:
    db.insert(conn, "quota_uses", user_id=user_id, reason=reason, ref_id=ref_id)
