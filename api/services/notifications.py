"""Bildirim servisi: gelen kutusuna bildirim yazar ve okuma durumunu yönetir.

Katman: servis. Bildirim metinleri api/config/messages.py içindeki NOTIFICATIONS tablosundandır, burada yalnız
yer tutucular doldurulur. Kullanan: talep, ilan, kimlik ve rozet akışlarındaki servisler.
"""
from __future__ import annotations

from typing import Any

from api.config.messages import NOTIFICATIONS
from api.core.clock import now_text
from api.core.context import Ctx
from api.core.errors import AppError
from api.repositories import notifications as repo


def notify(ctx: Ctx, user_id: int, kind: str, target: tuple[str, int] | None = None, **params: Any) -> None:
    """Kullanıcıya bildirim ekler. kind şablonu seçer, params {title} gibi yerleri doldurur.

    target (tür, id) çifti, istemcinin bildirime tıklayınca hangi ekrana gideceğini bilmesi içindir."""
    text = NOTIFICATIONS[kind]
    target_type, target_id = target or (None, None)
    repo.add(ctx.conn, user_id=user_id, kind=kind, title=text["title"].format(**params),
             body=text["body"].format(**params), target_type=target_type, target_id=target_id)


def notify_once(ctx: Ctx, user_id: int, kind: str, target: tuple[str, int], **params: Any) -> None:
    """Aynı konuda okunmamış bildirim varsa yenisini yazmaz: her mesajda bildirim üretilse gelen kutusu dolardı.

    Örnek: Mehmet 10 mesaj yazar, Ayşe'nin kutusunda tek "yeni mesaj" bildirimi görünür, Ayşe okuyunca yenisi açılır."""
    if not repo.has_unread(ctx.conn, user_id, kind, target[1]):
        notify(ctx, user_id, kind, target, **params)


def inbox(ctx: Ctx, user: dict, unread_only: bool, limit: int) -> list[dict]:
    """Kullanıcının gelen kutusu."""
    return repo.inbox(ctx.conn, user["id"], unread_only, limit)


def unread_count(ctx: Ctx, user: dict) -> int:
    """Okunmamış bildirim sayısı."""
    return repo.unread_count(ctx.conn, user["id"])


def mark_read(ctx: Ctx, user: dict, notification_id: int) -> None:
    """Bildirimi okundu yapar. Yoksa veya başkasınınsa 404 verir (başkasının bildirimi var olduğu sızdırılmaz)."""
    if not repo.mark_read(ctx.conn, user["id"], notification_id, now_text()):
        raise AppError("notification.not_found", 404)


def mark_all_read(ctx: Ctx, user: dict) -> None:
    """Bütün bildirimleri okundu yapar."""
    repo.mark_all_read(ctx.conn, user["id"], now_text())
