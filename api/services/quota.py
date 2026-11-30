"""Weekly application quota: limits how many things one person can ask for in a rolling window."""
from __future__ import annotations

from datetime import timedelta

from api.core.clock import from_text, to_text, utcnow
from api.core.context import Ctx
from api.core.errors import AppError
from api.repositories import quota as repo
from api.schemas.accounts import is_verified
from api.schemas.listings import QuotaOut


def usage(ctx: Ctx, user: dict) -> QuotaOut:
    settings = ctx.settings
    # Verified identity earns a higher limit: the account is harder to fake, so abuse costs more.
    limit = settings.weekly_quota_identity if is_verified(user, "identity") else settings.weekly_quota_basic
    length = timedelta(days=settings.quota_window_days)
    window = repo.window(ctx.conn, user["id"], to_text(utcnow() - length))
    full = window["used"] >= limit
    return QuotaOut(used=window["used"], limit=limit, remaining=max(0, limit - window["used"]),
                    window_days=settings.quota_window_days,
                    next_slot_at=from_text(window["oldest"]) + length if full else None)


def consume(ctx: Ctx, user: dict, reason: str, ref_id: int) -> None:
    """Checks and records one application. Runs inside the caller's transaction."""
    if usage(ctx, user).remaining <= 0:
        raise AppError("quota.exceeded", 429, days=ctx.settings.quota_window_days)
    repo.add(ctx.conn, user["id"], reason, ref_id)
