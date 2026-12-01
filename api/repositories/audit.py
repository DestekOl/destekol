"""Denetim kaydı (audit_logs) ve yönetici özet istatistikleri.

Katman: repository. Denetim kaydı yalnız eklenir, değiştirilemez ve silinemez (0007 trigger'ları).
Kullanan: api/services/audit.py ve yönetici router'ı.
"""
from __future__ import annotations

import json
from sqlite3 import Connection

from api.core import database as db


def add(conn: Connection, actor_id: int | None, action: str, detail: dict, ip: str | None) -> None:
    """Denetim kaydı ekler. detail JSON metni olarak saklanır (audit_logs.detail sütunu json_valid ile denetlenir)."""
    db.insert(conn, "audit_logs", actor_id=actor_id, action=action,
              detail=json.dumps(detail, ensure_ascii=False), ip_address=ip)


def recent(conn: Connection, action: str | None, limit: int) -> list[db.Row]:
    """En yeni denetim kayıtları, isteğe bağlı olay türüne göre süzülür. İşlemi yapan kişinin adı LEFT JOIN ile gelir (sistem olaylarında kişi olmayabilir)."""
    where = db.Where().add("a.action = ?", action)
    rows = db.many(conn, "SELECT a.*, u.first_name || ' ' || u.last_name AS actor_name FROM audit_logs a"
                         f" LEFT JOIN users u ON u.id = a.actor_id {where.sql} ORDER BY a.id DESC LIMIT ?",
                   *where.params, limit)
    # Veritabanında metin olan JSON, cevapta sözlük olsun diye çözülür.
    for row in rows:
        row["detail"] = json.loads(row["detail"])
    return rows


def _counts(conn: Connection, sql: str) -> dict[str, int]:
    """İki sütunlu GROUP BY sonucunu {anahtar: sayı} sözlüğüne çevirir."""
    return {row[0]: row[1] for row in conn.execute(sql)}


def overview(conn: Connection, since: str) -> dict:
    """Yönetici panosu için tek çağrıda özet sayılar: kullanıcılar, ilanlar, talepler, teslimler, şikayetler. `since` hafta başıdır."""
    users = db.one(conn, """
        SELECT count(*) AS total, coalesce(sum(created_at > ?), 0) AS new_this_week,
               coalesce(sum(account_type = 'ORGANIZATION'), 0) AS organizations,
               count(email_verified_at) AS email_verified, count(phone_verified_at) AS phone_verified,
               coalesce(sum(identity_status = 'APPROVED'), 0) AS identity_verified,
               coalesce(sum(identity_status = 'PENDING'), 0) AS identity_pending,
               count(edu_verified_at) AS students
        FROM v_users WHERE role = 'USER' AND status <> 'DELETED'""", since)
    return {
        "users": users,
        "listings": _counts(conn, "SELECT status, count(*) FROM listings GROUP BY status"),
        "listings_pending_review": db.scalar(
            conn, "SELECT count(*) FROM listings WHERE review_status = 'PENDING' AND status = 'ACTIVE'"),
        "active_by_category": _counts(conn, "SELECT category_code, count(*) FROM v_listings WHERE status = 'ACTIVE'"
                                            " AND review_status = 'APPROVED' GROUP BY category_code"),
        "delivered_by_category": _counts(
            conn, "SELECT l.category_code, sum(r.quantity) FROM requests r JOIN v_listings l ON l.id = r.listing_id"
                  " WHERE r.status = 'DELIVERED' GROUP BY l.category_code"),
        "requests": _counts(conn, "SELECT status, count(*) FROM requests GROUP BY status"),
        "delivered_this_week": db.scalar(
            conn, "SELECT count(*) FROM requests WHERE status = 'DELIVERED' AND delivered_at > ?", since),
        "no_shows": db.scalar(conn, "SELECT count(*) FROM meetings WHERE status = 'NO_SHOW'"),
        "open_reports": db.scalar(conn, "SELECT count(*) FROM reports WHERE status = 'OPEN'"),
    }
