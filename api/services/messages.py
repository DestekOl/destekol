"""Mesajlaşma servisi: bir talebin iki tarafı arasındaki yazışma.

Katman: servis. Yalnız talebin veren ve alan tarafları yazışabilir (hem burada hem trigger'da denetlenir).
Reddedilmiş veya iptal edilmiş taleplerde yazışma kapanır.
"""
from __future__ import annotations

from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.repositories import messages as repo
from api.schemas.requests import MessageOut
from api.services import requests
from api.services.notifications import notify_once


def conversation(ctx: Ctx, user: dict, request_id: int) -> list[MessageOut]:
    """Yazışmayı açar: karşı tarafın mesajlarını okundu yapar ve bütün mesajları döndürür. Taraf olmayan 404 alır."""
    requests.get_for_party(ctx, user, request_id)
    repo.mark_read(ctx.conn, request_id, user["id"], now_text())
    return [MessageOut.build(row, user["id"]) for row in repo.for_request(ctx.conn, request_id)]


def send(ctx: Ctx, user: dict, request_id: int, body: str) -> MessageOut:
    """Mesaj gönderir ve karşı tarafa (aynı konuşma için en çok bir) bildirim düşer."""
    # Bilerek denetim kaydı tutulmaz: yazışma özel konuşmadır, yönetim geçmişi değildir.
    with transaction(ctx.conn):
        row = requests.get_for_party(ctx, user, request_id)
        if row["status"] in ("REJECTED", "CANCELLED"):
            raise AppError("message.closed", 409)
        message_id = repo.create(ctx.conn, request_id, user["id"], body.strip())
        notify_once(ctx, requests.other_party(row, user["id"]), "message.new", ("request", request_id),
                    title=row["listing_title"])
    return MessageOut.build(repo.get(ctx.conn, message_id), user["id"])
