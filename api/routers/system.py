from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from api.config import catalog
from api.routers.deps import CtxDep
from api.schemas.listings import CategoryOut
from api.services import categories

router = APIRouter(tags=["system"])


@router.get("/health")
def health(ctx: CtxDep) -> dict[str, str]:
    ctx.conn.execute("SELECT 1 FROM users LIMIT 1")
    return {"status": "ok", "version": ctx.settings.app_version}


@router.get("/meta")
def meta(ctx: CtxDep) -> dict[str, Any]:
    """Shared catalogue: web and mobile draw their forms and filters from this one answer."""
    s = ctx.settings
    return {
        "app": {"name": s.app_name, "version": s.app_version},
        "categories": [CategoryOut(**row) for row in categories.all_rows(ctx)],
        "upcoming": catalog.UPCOMING,
        "kinds": catalog.LISTING_KINDS,
        "conditions": catalog.CONDITIONS,
        "safe_point_types": catalog.SAFE_POINT_TYPES,
        "report_reasons": catalog.REPORT_REASONS,
        "badges": {code: {k: v for k, v in b.items() if k != "rule"} for code, b in catalog.BADGES.items()},
        "provinces": catalog.PROVINCES,
        "rules": {
            "review_required": s.review_required,
            "required_verifications": s.required_verifications,
            "weekly_quota_basic": s.weekly_quota_basic,
            "weekly_quota_identity": s.weekly_quota_identity,
            "quota_window_days": s.quota_window_days,
            "edu_suffixes": s.edu_suffixes,
            "code_length": s.code_length,
            "max_tags_per_listing": s.max_tags_per_listing,
            "max_upload_mb": s.max_upload_bytes // (1024 * 1024),
            "no_show_grace_minutes": s.no_show_grace_minutes,
        },
        "map": {"lat": s.default_lat, "lon": s.default_lon, "radius_km": s.default_radius_km},
    }
