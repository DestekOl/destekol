from __future__ import annotations

from datetime import timedelta
from typing import Any

from api.core.clock import to_text, utcnow
from api.core.context import Ctx
from api.repositories import audit as repo

OVERVIEW_DAYS = 7


def record(ctx: Ctx, actor_id: int | None, action: str, **detail: Any) -> None:
    """Runs inside the caller's transaction: an action and its audit row exist together or not at all."""
    repo.add(ctx.conn, actor_id, action, detail, ctx.ip)


def recent(ctx: Ctx, action: str | None, limit: int) -> list[dict]:
    return repo.recent(ctx.conn, action, limit)


def overview(ctx: Ctx) -> dict:
    return repo.overview(ctx.conn, to_text(utcnow() - timedelta(days=OVERVIEW_DAYS)))
