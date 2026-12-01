"""Mesaj tablosu sorguları (messages).

Katman: repository. Mesajlaşma talep başınadır: yalnız talebin iki tarafı mesaj atabilir (0007 trigger'ı).
Kullanan: api/services/messages.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def for_request(conn: Connection, request_id: int) -> list[db.Row]:
    """Talepteki bütün mesajlar, eskiden yeniye."""
    return db.many(conn, "SELECT * FROM messages WHERE request_id = ? ORDER BY id", request_id)


def get(conn: Connection, message_id: int) -> db.Row:
    """Mesajı id ile getirir. Yeni eklenen mesajın cevabını kurmak için kullanılır, bu yüzden her zaman vardır."""
    return db.one(conn, "SELECT * FROM messages WHERE id = ?", message_id)


def mark_read(conn: Connection, request_id: int, reader_id: int, now: str) -> None:
    """Okuyan kişiye ait olmayan, okunmamış mesajları okundu yapar (kişi kendi mesajını okumuş sayılmaz)."""
    conn.execute("UPDATE messages SET read_at = ? WHERE request_id = ? AND sender_id <> ? AND read_at IS NULL",
                 (now, request_id, reader_id))


def create(conn: Connection, request_id: int, sender_id: int, body: str) -> int:
    """Mesaj ekler. Gönderen talebin tarafı değilse trigger reddeder."""
    return db.insert(conn, "messages", request_id=request_id, sender_id=sender_id, body=body)


def unread_counts(conn: Connection, user_id: int, request_ids: list[int]) -> dict[int, int]:
    """Verilen taleplerdeki okunmamış mesaj sayıları, tek sorguyla {talep id: sayı}. Her talep için ayrı sorgu atmayı önler."""
    marks = ", ".join("?" * len(request_ids))
    rows = db.many(conn, f"SELECT request_id, count(*) AS n FROM messages WHERE request_id IN ({marks})"
                         " AND sender_id <> ? AND read_at IS NULL GROUP BY request_id", *request_ids, user_id)
    return {r["request_id"]: r["n"] for r in rows}
