"""Topluluk uç noktaları: herkese açık profil, şikayet ve bildirim kutusu.

Katman: router. Profil girişsiz görülebilir, diğerleri giriş ister.
"""
from __future__ import annotations

from fastapi import APIRouter, Query

from api.routers.deps import CtxDep, UserDep, ViewerDep
from api.schemas.trust import NotificationOut, ProfileOut, ReportCreated, ReportIn, UnreadOut
from api.services import notifications, trust

router = APIRouter()


@router.get("/users/{user_id}/profile", response_model=ProfileOut, tags=["trust"])
def profile(user_id: int, ctx: CtxDep, viewer: ViewerDep):
    """Herkese açık profil: puan özeti, bağış sayıları, rozetler ve son yorumlar. Giriş gerekmez; anahtar varsa
    yönetici kendi profilini de görebilir."""
    return trust.profile(ctx, user_id, viewer)


@router.post("/reports", response_model=ReportCreated, status_code=201, tags=["trust"])
def report(data: ReportIn, ctx: CtxDep, user: UserDep):
    """İlan veya kullanıcıyı şikayet eder. Kendini şikayet edemez, aynı hedefe ikinci açık şikayet açılamaz."""
    return ReportCreated(id=trust.report(ctx, user, data))


@router.get("/notifications", response_model=list[NotificationOut], tags=["notifications"])
def inbox(ctx: CtxDep, user: UserDep, unread_only: bool = False, limit: int = Query(default=50, ge=1, le=200)):
    """Bildirim kutusu, en yeni üstte. unread_only=true ise yalnız okunmamışlar."""
    return notifications.inbox(ctx, user, unread_only, limit)


@router.get("/notifications/unread-count", response_model=UnreadOut, tags=["notifications"])
def unread_count(ctx: CtxDep, user: UserDep):
    """Okunmamış bildirim sayısı (uygulama simgesindeki rozet için)."""
    return UnreadOut(count=notifications.unread_count(ctx, user))


@router.post("/notifications/read-all", status_code=204, tags=["notifications"])
def mark_all_read(ctx: CtxDep, user: UserDep) -> None:
    """Bütün bildirimleri okundu yapar."""
    notifications.mark_all_read(ctx, user)


@router.post("/notifications/{notification_id}/read", status_code=204, tags=["notifications"])
def mark_read(notification_id: int, ctx: CtxDep, user: UserDep) -> None:
    """Tek bildirimi okundu yapar."""
    notifications.mark_read(ctx, user, notification_id)
