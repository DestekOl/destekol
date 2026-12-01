"""Kategori tablosu sorguları (categories).

Katman: repository. Kategoriler veritabanında tutulur (kod değişmeden yönetici yenisini ekleyebilsin diye).
Kullanan: api/services/categories.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def all_rows(conn: Connection, include_inactive: bool) -> list[db.Row]:
    """Kategoriler sort_order sırasıyla. Pasif olanlar yalnız yöneticiye gösterilir."""
    condition = "" if include_inactive else "WHERE active = 1"
    return db.many(conn, f"SELECT * FROM categories {condition} ORDER BY sort_order, id")


def get(conn: Connection, category_id: int) -> db.Row | None:
    """Kategoriyi id ile getirir."""
    return db.one(conn, "SELECT * FROM categories WHERE id = ?", category_id)


def by_code(conn: Connection, code: str) -> db.Row | None:
    """Kategoriyi kısa koduyla (FOOD gibi) getirir. İlan formu id değil kod gönderir."""
    return db.one(conn, "SELECT * FROM categories WHERE code = ?", code)


def create(conn: Connection, **values) -> int:
    """Kategori ekler."""
    return db.insert(conn, "categories", **values)


def update(conn: Connection, category_id: int, **values) -> None:
    """Kategori alanlarını günceller."""
    db.update(conn, "categories", category_id, **values)
