from __future__ import annotations

from typing import Any

from api.config.messages import NOTIFICATIONS
from api.core.clock import now_text
from api.core.context import Ctx
from api.core.errors import AppError
from api.repositories import notifications as repo


def notify(ctx: Ctx, user_id: int, kind: str, target: tuple[str, int] | None = None, **params: Any) -> None:
    text = NOTIFICATIONS[kind]
    target_type, target_id = target or (None, None)
    repo.add(ctx.conn, user_id=user_id, kind=kind, title=text["title"].format(**params),
             body=text["body"].format(**params), target_type=target_type, target_id=target_id)


def notify_once(ctx: Ctx, user_id: int, kind: str, target: tuple[str, int], **params: Any) -> None:
    """One unread entry per conversation is enough; a chat must not flood the inbox."""
    if not repo.has_unread(ctx.conn, user_id, kind, target[1]):
        notify(ctx, user_id, kind, target, **params)


def inbox(ctx: Ctx, user: dict, unread_only: bool, limit: int) -> list[dict]:
    return repo.inbox(ctx.conn, user["id"], unread_only, limit)


def unread_count(ctx: Ctx, user: dict) -> int:
    return repo.unread_count(ctx.conn, user["id"])


def mark_read(ctx: Ctx, user: dict, notification_id: int) -> None:
    if not repo.mark_read(ctx.conn, user["id"], notification_id, now_text()):
        raise AppError("notification.not_found", 404)


def mark_all_read(ctx: Ctx, user: dict) -> None:
    repo.mark_all_read(ctx.conn, user["id"], now_text())
