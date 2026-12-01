"""Kategori servisi: kategorileri listeler ve yönetici için ekler veya günceller.

Katman: servis. Kategoriler veritabanında olduğu için yeni kategori kod değişmeden eklenebilir.
"""
from __future__ import annotations

from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.repositories import categories as repo
from api.repositories import tags as tags_repo
from api.schemas.listings import CategoryIn
from api.services import audit


def all_rows(ctx: Ctx, include_inactive: bool = False) -> list[dict]:
    """Kategorileri döndürür. Pasifler yalnız istenirse gelir."""
    return repo.all_rows(ctx.conn, include_inactive)


def active_by_code(ctx: Ctx, code: str) -> dict:
    """Aktif kategoriyi koduyla getirir. Yoksa veya pasifse 422 verir: ilan formundaki geçersiz değer girdi hatasıdır."""
    category = repo.by_code(ctx.conn, code)
    if category is None or not category["active"]:
        raise AppError("category.not_found", 422)
    return category


def save(ctx: Ctx, admin: dict, data: CategoryIn, category_id: int | None = None) -> dict:
    """Kategori ekler (id yoksa) veya günceller. Kod ve ad tekrarını veritabanındaki UNIQUE kısıtı yakalar."""
    with transaction(ctx.conn):
        if category_id is None:
            category_id = repo.create(ctx.conn, **data.model_dump())
        elif repo.get(ctx.conn, category_id) is None:
            raise AppError("category.not_found", 404)
        else:
            repo.update(ctx.conn, category_id, **data.model_dump())
        audit.record(ctx, admin["id"], "category.saved", category_id=category_id, code=data.code)
    return repo.get(ctx.conn, category_id)


def popular_tags(ctx: Ctx, category: str | None, key: str | None) -> list[dict]:
    """İlan formundaki etiket önerileri."""
    return tags_repo.popular(ctx.conn, category, key)
