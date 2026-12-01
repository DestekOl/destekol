"""Doğrulama kodu tablosu sorguları (verification_codes).

Katman: repository. Kod düz haliyle değil özetiyle saklanır. Kullanan: api/services/verification.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def last_created_at(conn: Connection, user_id: int, channel: str) -> str | None:
    """Bu kanaldaki en son kodun oluşma anı. Yeniden gönderme bekleme süresini hesaplamak için kullanılır."""
    return db.scalar(conn, "SELECT max(created_at) FROM verification_codes WHERE user_id = ? AND channel = ?",
                     user_id, channel)


def active(conn: Connection, user_id: int, channel: str) -> db.Row | None:
    """Kullanılmamış (consumed_at boş) en yeni kod. Süre ve deneme kontrolünü servis yapar."""
    return db.one(conn, "SELECT * FROM verification_codes WHERE user_id = ? AND channel = ? AND consumed_at IS NULL"
                        " ORDER BY id DESC LIMIT 1", user_id, channel)


def consume_all(conn: Connection, user_id: int, channel: str, now: str) -> None:
    """Bekleyen eski kodları kullanılmış sayar: yeni kod istenince eskisi geçersiz olur, aynı anda tek kod geçerlidir."""
    conn.execute("UPDATE verification_codes SET consumed_at = ? WHERE user_id = ? AND channel = ?"
                 " AND consumed_at IS NULL", (now, user_id, channel))


def create(conn: Connection, **values) -> int:
    """Yeni kod kaydı ekler."""
    return db.insert(conn, "verification_codes", **values)


def add_attempt(conn: Connection, code_id: int) -> None:
    """Yanlış deneme sayısını bir artırır (kaba kuvveti sınırlamak için)."""
    conn.execute("UPDATE verification_codes SET attempts = attempts + 1 WHERE id = ?", (code_id,))


def delete_for_user(conn: Connection, user_id: int) -> None:
    """Kişinin bütün kodlarını siler (hesap kapatılırken)."""
    conn.execute("DELETE FROM verification_codes WHERE user_id = ?", (user_id,))
