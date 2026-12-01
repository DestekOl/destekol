"""İlan tablosu sorguları (listings ve v_listings görünümü).

Katman: repository. Okumalar v_listings görünümünden yapılır: kategori ve sahip bilgisi hazır birleşik gelir.
Yazmalar listings tablosuna gider. Kullanan: api/services/listings.py ve moderation.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db
from api.core.text import fold, like_pattern

# "Açık" ilan: yayında (ACTIVE) veya stoğu bitmiş ama teslimleri süren (EXHAUSTED) ilan.
_OPEN_SQL = "status IN ('ACTIVE', 'EXHAUSTED')"
# Yönetici listesinin üst sınırı: tek cevap çok büyümesin.
ADMIN_LIST_LIMIT = 200


def get(conn: Connection, listing_id: int) -> db.Row | None:
    """İlanı kategori ve sahip bilgisiyle getirir (v_listings)."""
    return db.one(conn, "SELECT * FROM v_listings WHERE id = ?", listing_id)


def create(conn: Connection, **values) -> int:
    """İlan ekler."""
    return db.insert(conn, "listings", **values)


def update(conn: Connection, listing_id: int, **values) -> None:
    """İlan alanlarını günceller."""
    db.update(conn, "listings", listing_id, **values)


def open_ids(conn: Connection, owner_id: int) -> list[int]:
    """Sahibinin açık ilanlarının id listesi (açık ilan üst sınırını denetlemek için)."""
    return [r["id"] for r in db.many(conn, f"SELECT id FROM listings WHERE owner_id = ? AND {_OPEN_SQL}", owner_id)]


def due_ids(conn: Connection, now: str) -> list[int]:
    """Süresi dolmuş ve hâlâ yayında olan ilanların id listesi (bakım turu bunları kapatır)."""
    # Stoğu biten (EXHAUSTED) ilan teslimlerini bekler, süre dolsa da kapatılmaz. Stok geri gelirse yeniden süreye tabi olur.
    rows = db.many(conn, "SELECT id FROM listings WHERE status = 'ACTIVE' AND expires_at <= ?", now)
    return [r["id"] for r in rows]


def for_owner(conn: Connection, owner_id: int, status: str | None) -> list[db.Row]:
    """Sahibinin ilanları, isteğe bağlı duruma göre süzülür. En yeni üstte."""
    where = db.Where().add("owner_id = ?", owner_id).add("status = ?", status)
    return db.many(conn, f"SELECT * FROM v_listings {where.sql} ORDER BY id DESC", *where.params)


def feed(conn: Connection, now: str, *, kind: str | None, category: str | None, city: str | None, q: str | None,
         owner_id: int | None, tags: list[tuple[str, str]],
         box: tuple[float, float, float, float] | None) -> list[db.Row]:
    """Herkese açık ilan akışı: yalnız onaylı, yayında ve süresi dolmamış ilanlar. Süzgeçler isteğe bağlıdır.

    q: başlık, açıklama veya etiket değerinde arar. tags: verilen her anahtar/değer çiftine sahip ilanlar (hepsi gerekir).
    box: enlem/boylam kutusu (yarıçap araması için kaba ön eleme, tam uzaklığı servis hesaplar)."""
    where = db.Where().add("review_status = ?", "APPROVED").add("status = ?", "ACTIVE").add("expires_at > ?", now)
    where.add("kind = ?", kind).add("category_code = ?", category).add("city = ?", city).add("owner_id = ?", owner_id)
    if q:
        # Başlık ve açıklama fold() ile Türkçe'ye uygun küçültülür. Etiketler zaten küçük harf saklandığı için olduğu gibi aranır.
        like = like_pattern(fold(q.strip()))
        where.add("(fold(title) LIKE ? ESCAPE '\\' OR fold(description) LIKE ? ESCAPE '\\' OR EXISTS ("
                  "SELECT 1 FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id"
                  " WHERE lt.listing_id = v_listings.id AND t.value LIKE ? ESCAPE '\\'))", like, like, like)
    # Her etiket çifti için ayrı EXISTS: ilan hepsine sahip olmalı (ve), biri yeterli değil.
    for key, value in tags:
        where.add("EXISTS (SELECT 1 FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id"
                  " WHERE lt.listing_id = v_listings.id AND t.key = ? AND t.value = ?)", key, value)
    if box:
        where.add("latitude BETWEEN ? AND ? AND longitude BETWEEN ? AND ?", *box)
    return db.many(conn, f"SELECT * FROM v_listings {where.sql} ORDER BY id DESC", *where.params)


def admin_search(conn: Connection, review_status: str | None, status: str | None, q: str | None) -> list[db.Row]:
    """Yönetici araması: onay ve yaşam durumuna göre süzer, başlıkta arar. Sınırlı sayıda sonuç döner."""
    where = db.Where().add("review_status = ?", review_status).add("status = ?", status)
    if q:
        where.add("fold(title) LIKE ? ESCAPE '\\'", like_pattern(fold(q)))
    return db.many(conn, f"SELECT * FROM v_listings {where.sql} ORDER BY id DESC LIMIT {ADMIN_LIST_LIMIT}",
                   *where.params)
