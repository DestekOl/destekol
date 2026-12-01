"""Buluşma ve güvenli nokta sorguları (meetings, safe_points).

Katman: repository. Bir talebin en çok bir buluşması vardır (meetings.request_id UNIQUE).
Kullanan: api/services/meetings.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def get(conn: Connection, request_id: int) -> db.Row | None:
    """Talebin buluşma planını getirir, planlanmadıysa None."""
    return db.one(conn, "SELECT * FROM meetings WHERE request_id = ?", request_id)


def save(conn: Connection, request_id: int, safe_point_id: int, meeting_at: str | None, set_by: int, now: str) -> None:
    """Buluşmayı kaydeder. Yeniden planlama mevcut buluşmayı taşır, ikinci kayıt açmaz: talep başına tek buluşma vardır.

    ON CONFLICT ... DO UPDATE (upsert): kayıt yoksa ekler, varsa günceller. Tek sorguda olduğu için iki ayrı istek çakışmaz.
    """
    conn.execute("INSERT INTO meetings (request_id, safe_point_id, meeting_at, set_by) VALUES (?, ?, ?, ?)"
                 " ON CONFLICT (request_id) DO UPDATE SET safe_point_id = excluded.safe_point_id,"
                 " meeting_at = excluded.meeting_at, set_by = excluded.set_by, updated_at = ?",
                 (request_id, safe_point_id, meeting_at, set_by, now))


def mark_no_show(conn: Connection, request_id: int, absent_user_id: int, now: str) -> None:
    """Buluşmaya gelmeyen kişiyi işaretler. Tablodaki CHECK, NO_SHOW durumunda absent_user_id dolu olmasını zorunlu kılar."""
    db.update(conn, "meetings", request_id, key="request_id", status="NO_SHOW", absent_user_id=absent_user_id,
              updated_at=now)


# --- güvenli noktalar ---

def safe_point(conn: Connection, point_id: int) -> db.Row | None:
    """Güvenli noktayı id ile getirir."""
    return db.one(conn, "SELECT * FROM safe_points WHERE id = ?", point_id)


def safe_points(conn: Connection, city: str | None, include_inactive: bool) -> list[db.Row]:
    """Güvenli noktalar, isteğe bağlı şehre göre. Pasif olanlar yalnız yöneticiye gösterilir."""
    where = db.Where().add("city = ?", city)
    if not include_inactive:
        where.add("active = 1")
    return db.many(conn, f"SELECT * FROM safe_points {where.sql} ORDER BY city, name", *where.params)


def create_safe_point(conn: Connection, **values) -> int:
    """Güvenli nokta ekler."""
    return db.insert(conn, "safe_points", **values)


def update_safe_point(conn: Connection, point_id: int, **values) -> None:
    """Güvenli nokta alanlarını günceller."""
    db.update(conn, "safe_points", point_id, **values)
