"""Teslim kodu tablosu sorguları (handovers).

Katman: repository. Teslim kodu (QR anahtarı ve PIN), talep onaylanınca oluşur ve doğru girilince used_at dolar.
Kullanan: api/services/handover.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def get(conn: Connection, request_id: int) -> db.Row | None:
    """Talebin teslim kodunu getirir. Talep ile 1:1 ilişkidir (birincil anahtar request_id)."""
    return db.one(conn, "SELECT * FROM handovers WHERE request_id = ?", request_id)


def create(conn: Connection, request_id: int, token: str, pin: str) -> None:
    """Teslim kodu oluşturur. Talep onaylı değilse trigger reddeder (trg_handovers_insert_guard)."""
    db.insert(conn, "handovers", request_id=request_id, token=token, pin=pin)


def mark_used(conn: Connection, request_id: int, now: str) -> None:
    """Kodu kullanılmış işaretler. Bundan sonra talep DELIVERED olabilir (trg_requests_deliver_guard)."""
    db.update(conn, "handovers", request_id, key="request_id", used_at=now)
