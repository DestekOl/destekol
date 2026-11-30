"""Public profiles, reports and the notification inbox."""
from __future__ import annotations

from fastapi import APIRouter, Query

from api.routers.deps import CtxDep, UserDep
from api.schemas.trust import NotificationOut, ProfileOut, ReportCreated, ReportIn, UnreadOut
from api.services import notifications, trust

router = APIRouter()


@router.get("/users/{user_id}/profile", response_model=ProfileOut, tags=["trust"])
def profile(user_id: int, ctx: CtxDep):
    return trust.profile(ctx, user_id)


@router.post("/reports", response_model=ReportCreated, status_code=201, tags=["trust"])
def report(data: ReportIn, ctx: CtxDep, user: UserDep):
    return ReportCreated(id=trust.report(ctx, user, data))


@router.get("/notifications", response_model=list[NotificationOut], tags=["notifications"])
def inbox(ctx: CtxDep, user: UserDep, unread_only: bool = False, limit: int = Query(default=50, ge=1, le=200)):
    return notifications.inbox(ctx, user, unread_only, limit)


@router.get("/notifications/unread-count", response_model=UnreadOut, tags=["notifications"])
def unread_count(ctx: CtxDep, user: UserDep):
    return UnreadOut(count=notifications.unread_count(ctx, user))


@router.post("/notifications/read-all", status_code=204, tags=["notifications"])
def mark_all_read(ctx: CtxDep, user: UserDep) -> None:
    notifications.mark_all_read(ctx, user)


@router.post("/notifications/{notification_id}/read", status_code=204, tags=["notifications"])
def mark_read(notification_id: int, ctx: CtxDep, user: UserDep) -> None:
    notifications.mark_read(ctx, user, notification_id)
