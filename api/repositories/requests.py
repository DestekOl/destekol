"""Talep tablosu sorguları (requests ve v_requests görünümü).

Katman: repository. Talebin veren ve alan tarafı ilan türünden türetilir (v_requests). Kullanan: api/services/requests.py,
handover.py, meetings.py ve badges.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db

# "Açık" talep: beklemede veya onaylı (henüz teslim edilmemiş ya da kapanmamış).
_OPEN_SQL = "r.status IN ('PENDING', 'APPROVED')"

# Bir talep kartını çizmek için istemcinin ihtiyaç duyduğu her şey tek sorguda: ilan, kategori, buluşma ve iki tarafın adı.
# Veren (g) ve alan (v) aynı v_users görünümüne iki kez JOIN ile bağlanır. Buluşma yoksa LEFT JOIN ile alanlar boş gelir.
_DETAIL = """
SELECT r.*, l.photo_path, l.city, l.district, l.status AS listing_status, c.code AS category_code,
       m.status AS meeting_status, m.meeting_at, m.safe_point_id, m.set_by AS meeting_set_by, m.absent_user_id,
       g.first_name AS giver_first_name, g.last_name AS giver_last_name,
       g.organization_name AS giver_organization_name, g.identity_status AS giver_identity_status,
       v.first_name AS receiver_first_name, v.last_name AS receiver_last_name,
       v.organization_name AS receiver_organization_name, v.identity_status AS receiver_identity_status
FROM v_requests r
JOIN listings l ON l.id = r.listing_id
JOIN categories c ON c.id = l.category_id
JOIN v_users g ON g.id = r.giver_id
JOIN v_users v ON v.id = r.receiver_id
LEFT JOIN meetings m ON m.request_id = r.id
"""


def get(conn: Connection, request_id: int) -> db.Row | None:
    """Talebi bütün ayrıntılarıyla getirir."""
    return db.one(conn, f"{_DETAIL} WHERE r.id = ?", request_id)


def create(conn: Connection, **values) -> int:
    """Talep ekler. Kurallar (kendi ilanına talep, stok, tekrar talep) trigger ve indekslerle denetlenir."""
    return db.insert(conn, "requests", **values)


def set_status(conn: Connection, request_id: int, status: str, **values) -> None:
    """Talebin durumunu değiştirir. Geçişin yasal olup olmadığını trigger denetler (trg_requests_transition_guard)."""
    db.update(conn, "requests", request_id, status=status, **values)


def pending_count(conn: Connection, listing_id: int) -> int:
    """İlanda bekleyen talep sayısı (üst sınır denetimi için)."""
    return db.scalar(conn, "SELECT count(*) FROM requests WHERE listing_id = ? AND status = 'PENDING'", listing_id)


def open_for_listing(conn: Connection, listing_id: int) -> list[db.Row]:
    """İlandaki açık talepler (ilan kapanırken hepsi sonlandırılır)."""
    return db.many(conn, f"{_DETAIL} WHERE r.listing_id = ? AND {_OPEN_SQL}", listing_id)


def open_by_requester(conn: Connection, user_id: int) -> list[db.Row]:
    """Kişinin gönderdiği açık talepler (hesap kapanırken iptal edilir)."""
    return db.many(conn, f"{_DETAIL} WHERE r.requester_id = ? AND {_OPEN_SQL}", user_id)


def approved_for_giver(conn: Connection, giver_id: int, request_id: int | None) -> list[db.Row]:
    """Verenin onaylı, teslimi bekleyen talepleri. Teslim kodu okutulurken hangi talebe ait olduğunu bulmak için kullanılır."""
    where = db.Where().add("r.giver_id = ?", giver_id).add("r.status = ?", "APPROVED").add("r.id = ?", request_id)
    return db.many(conn, f"{_DETAIL} {where.sql}", *where.params)


def for_user(conn: Connection, user_id: int, direction: str, scope: str, listing_id: int | None) -> list[db.Row]:
    """Kişinin talepleri. direction: outgoing (gönderdiğim), incoming (ilanlarıma gelen), diğeri ikisi birden.
    scope: active (açık), history (kapanmış), diğeri hepsi."""
    where = db.Where()
    if direction == "outgoing":
        where.add("r.requester_id = ?", user_id)
    elif direction == "incoming":
        where.add("r.owner_id = ?", user_id)
    else:
        where.add("(r.requester_id = ? OR r.owner_id = ?)", user_id, user_id)
    if scope == "active":
        where.add(_OPEN_SQL)
    elif scope == "history":
        where.add(f"NOT ({_OPEN_SQL})")
    where.add("r.listing_id = ?", listing_id)
    return db.many(conn, f"{_DETAIL} {where.sql} ORDER BY r.id DESC", *where.params)


def latest_of(conn: Connection, user_id: int, listing_id: int) -> db.Row | None:
    """Kişinin bu ilana yaptığı en son talep (ilan sayfasında kendi talep durumunu göstermek için)."""
    return db.one(conn, f"{_DETAIL} WHERE r.listing_id = ? AND r.requester_id = ? ORDER BY r.id DESC LIMIT 1",
                  listing_id, user_id)


def given_total(conn: Connection, user_id: int, category: str | None = None) -> int:
    """Tamamlanan teslim sayısı, adet değil: tek seferde 50 kalem vermek rozet için tek bir iyilik sayılır.

    category verilirse yalnız o kategorideki teslimler sayılır (ör. kitap rozeti).
    """
    where = db.Where().add("r.giver_id = ?", user_id).add("r.status = ?", "DELIVERED").add("c.code = ?", category)
    return db.scalar(conn, "SELECT count(*) FROM v_requests r JOIN listings l ON l.id = r.listing_id"
                           f" JOIN categories c ON c.id = l.category_id {where.sql}", *where.params)
