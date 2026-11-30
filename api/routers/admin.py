from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Query

from api.routers.deps import AdminDep, CtxDep
from api.schemas.accounts import AdminUserOut, IdentityReviewIn, StatusChangeIn
from api.schemas.common import AccountStatus, IdentityStatus, ListingStatus, ReviewStatus
from api.schemas.listings import CategoryIn, CategoryOut, ListingOut, RemoveIn, ReviewIn
from api.schemas.requests import SafePointIn, SafePointOut
from api.schemas.trust import AuditOut, ReportOut, ReportResolveIn
from api.services import audit, categories, identity, meetings, moderation, trust

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview")
def overview(ctx: CtxDep, admin: AdminDep) -> dict[str, Any]:
    return audit.overview(ctx)


@router.get("/audit", response_model=list[AuditOut])
def audit_log(ctx: CtxDep, admin: AdminDep, action: str | None = None, limit: int = Query(default=100, ge=1, le=500)):
    return audit.recent(ctx, action, limit)


# --- users ---

@router.get("/users", response_model=list[AdminUserOut])
def users(ctx: CtxDep, admin: AdminDep, q: str | None = None, status: AccountStatus | None = None,
          identity_status: IdentityStatus | None = None):
    return identity.search(ctx, q, status, identity_status)


@router.post("/users/{user_id}/status", response_model=AdminUserOut)
def set_user_status(user_id: int, data: StatusChangeIn, ctx: CtxDep, admin: AdminDep):
    return identity.set_status(ctx, admin, user_id, data)


@router.post("/identity/{user_id}/review", response_model=AdminUserOut)
def review_identity(user_id: int, data: IdentityReviewIn, ctx: CtxDep, admin: AdminDep):
    return identity.review(ctx, admin, user_id, data)


# --- listings ---

@router.get("/listings", response_model=list[ListingOut])
def admin_listings(ctx: CtxDep, admin: AdminDep, review_status: ReviewStatus | None = None,
                   status: ListingStatus | None = None, q: str | None = None):
    return moderation.search(ctx, admin, review_status, status, q)


@router.post("/listings/{listing_id}/review", response_model=ListingOut)
def review_listing(listing_id: int, data: ReviewIn, ctx: CtxDep, admin: AdminDep):
    return moderation.review(ctx, admin, listing_id, data.decision == "APPROVE", data.note)


@router.post("/listings/{listing_id}/remove", response_model=ListingOut)
def remove_listing(listing_id: int, data: RemoveIn, ctx: CtxDep, admin: AdminDep):
    return moderation.remove(ctx, admin, listing_id, data.reason)


# --- categories ---

@router.get("/categories", response_model=list[CategoryOut])
def admin_categories(ctx: CtxDep, admin: AdminDep):
    return categories.all_rows(ctx, include_inactive=True)


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryIn, ctx: CtxDep, admin: AdminDep):
    return categories.save(ctx, admin, data)


@router.put("/categories/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, data: CategoryIn, ctx: CtxDep, admin: AdminDep):
    return categories.save(ctx, admin, data, category_id)


# --- safe points ---

@router.get("/safe-points", response_model=list[SafePointOut])
def admin_safe_points(ctx: CtxDep, admin: AdminDep, city: str | None = None):
    return meetings.safe_points(ctx, city, include_inactive=True)


@router.post("/safe-points", response_model=SafePointOut, status_code=201)
def create_safe_point(data: SafePointIn, ctx: CtxDep, admin: AdminDep):
    return meetings.save_safe_point(ctx, admin, data)


@router.put("/safe-points/{point_id}", response_model=SafePointOut)
def update_safe_point(point_id: int, data: SafePointIn, ctx: CtxDep, admin: AdminDep):
    return meetings.save_safe_point(ctx, admin, data, point_id)


# --- reports ---

@router.get("/reports", response_model=list[ReportOut])
def reports(ctx: CtxDep, admin: AdminDep, status: Literal["OPEN", "RESOLVED", "DISMISSED"] | None = None):
    return trust.reports(ctx, status)


@router.post("/reports/{report_id}/resolve", response_model=ReportOut)
def resolve_report(report_id: int, data: ReportResolveIn, ctx: CtxDep, admin: AdminDep):
    return trust.resolve(ctx, admin, report_id, data.status, data.note)
