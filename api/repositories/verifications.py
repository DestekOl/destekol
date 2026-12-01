"""Onay tablolarının sorguları: user_verifications (e-posta, telefon, öğrenci) ve identity_applications (T.C. kimlik).

Katman: repository. Okuma için v_users görünümü kullanılır, burada yazma ve tekillik sorguları vardır.
Kullanan: api/services/verification.py, identity.py ve accounts.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def mark_verified(conn: Connection, user_id: int, channel: str, target: str, at: str) -> None:
    """Kanalı doğrulanmış kaydeder. Kişi bu kanalı daha önce doğruladıysa (ör. öğrenci e-postası değişti) satır yenilenir."""
    conn.execute("INSERT INTO user_verifications (user_id, channel, target, verified_at) VALUES (?, ?, ?, ?)"
                 " ON CONFLICT (user_id, channel) DO UPDATE SET target = excluded.target,"
                 " verified_at = excluded.verified_at", (user_id, channel, target, at))


def target_taken(conn: Connection, channel: str, target: str, except_user: int) -> bool:
    """Adres bu kanalda başka bir hesapta doğrulanmış mı? (Kişinin kendisi sayılmaz.)"""
    return db.scalar(conn, "SELECT 1 FROM user_verifications WHERE channel = ? AND target = ? AND user_id <> ?",
                     channel, target, except_user) is not None


def add_application(conn: Connection, **values) -> int:
    """Kimlik başvurusu ekler. Aynı numaranın ikinci hesapta kullanımını UNIQUE kısıtı engeller."""
    return db.insert(conn, "identity_applications", **values)


def pending_application(conn: Connection, user_id: int) -> db.Row | None:
    """Kişinin inceleme bekleyen başvurusu (en çok bir tane olabilir)."""
    return db.one(conn, "SELECT * FROM identity_applications WHERE user_id = ? AND status = 'PENDING'", user_id)


def close_application(conn: Connection, application_id: int, **values) -> None:
    """Başvuruyu sonuçlandırır (durum, karar veren, not)."""
    db.update(conn, "identity_applications", application_id, **values)


def delete_for_user(conn: Connection, user_id: int) -> None:
    """Hesap kapanınca kişinin bütün onay ve kimlik kayıtlarını siler (KVKK)."""
    conn.execute("DELETE FROM user_verifications WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM identity_applications WHERE user_id = ?", (user_id,))
