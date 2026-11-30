from __future__ import annotations

from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.repositories import categories as repo
from api.repositories import tags as tags_repo
from api.schemas.listings import CategoryIn
from api.services import audit


def all_rows(ctx: Ctx, include_inactive: bool = False) -> list[dict]:
    return repo.all_rows(ctx.conn, include_inactive)


def active_by_code(ctx: Ctx, code: str) -> dict:
    category = repo.by_code(ctx.conn, code)
    if category is None or not category["active"]:
        raise AppError("category.not_found", 422)
    return category


def save(ctx: Ctx, admin: dict, data: CategoryIn, category_id: int | None = None) -> dict:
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
    return tags_repo.popular(ctx.conn, category, key)
