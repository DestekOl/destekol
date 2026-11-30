from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def get(conn: Connection, request_id: int) -> db.Row | None:
    return db.one(conn, "SELECT * FROM handovers WHERE request_id = ?", request_id)


def create(conn: Connection, request_id: int, token: str, pin: str) -> None:
    db.insert(conn, "handovers", request_id=request_id, token=token, pin=pin)


def mark_used(conn: Connection, request_id: int, now: str) -> None:
    db.update(conn, "handovers", request_id, key="request_id", used_at=now)
