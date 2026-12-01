"""Adres tablosu sorguları (addresses).

Katman: repository. SQL yalnız repository katmanında yazılır; iş kuralı burada değil servis katmanındadır.
Kullanan: api/services/addresses.py, api/services/accounts.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def get(conn: Connection, address_id: int) -> db.Row | None:
    """Tek adresi id ile getirir, yoksa None."""
    return db.one(conn, "SELECT * FROM addresses WHERE id = ?", address_id)


def for_user(conn: Connection, user_id: int) -> list[db.Row]:
    """Kişinin bütün adresleri. Varsayılan adres en üstte gelir."""
    return db.many(conn, "SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC, id", user_id)


def default(conn: Connection, user_id: int) -> db.Row | None:
    """Varsayılan adres, yoksa ilk eklenen adres, hiç adres yoksa None."""
    return db.one(conn, "SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC, id LIMIT 1", user_id)


def create(conn: Connection, **values) -> int:
    """Adres ekler, yeni id döndürür."""
    return db.insert(conn, "addresses", **values)


def update(conn: Connection, address_id: int, **values) -> None:
    """Verilen alanları günceller."""
    db.update(conn, "addresses", address_id, **values)


def make_default(conn: Connection, user_id: int, address_id: int) -> None:
    """Verilen adresi kişinin tek varsayılanı yapar (öncekini kapatıp yenisini açar)."""
    # İki adım gerekir: kısmi tekil indeks (uq_addresses_default) her an en çok bir varsayılana izin verir.
    # Önce eskiyi kapatmazsak yeni varsayılan, eskisiyle çakışıp reddedilirdi.
    conn.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
    conn.execute("UPDATE addresses SET is_default = 1 WHERE id = ?", (address_id,))


def delete(conn: Connection, address_id: int) -> None:
    """Adresi siler. Bu adresten açılmış ilanların address_id alanı SET NULL ile boşalır, ilan konumu kendi üzerinde kalır."""
    conn.execute("DELETE FROM addresses WHERE id = ?", (address_id,))


def delete_all(conn: Connection, user_id: int) -> None:
    """Kişinin bütün adreslerini siler (hesap kapatılırken kişisel veri silinir)."""
    conn.execute("DELETE FROM addresses WHERE user_id = ?", (user_id,))
