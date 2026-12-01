"""Sistem uç noktaları: sağlık denetimi ve istemci kataloğu (meta).

Katman: router. Giriş gerektirmez. İzleme araçları /health ile uygulamanın ve veritabanının ayakta olduğunu sorar.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from api.config import catalog
from api.routers.deps import CtxDep
from api.schemas.listings import CategoryOut
from api.services import categories

# Bütün yollar belgede "system" grubunda görünür.
router = APIRouter(tags=["system"])


@router.get("/health")
def health(ctx: CtxDep) -> dict[str, str]:
    """Sağlık denetimi: veritabanına basit bir sorgu atar, cevap verebiliyorsa uygulama sağlıklıdır."""
    ctx.conn.execute("SELECT 1 FROM users LIMIT 1")
    return {"status": "ok", "version": ctx.settings.app_version}


@router.get("/meta")
def meta(ctx: CtxDep) -> dict[str, Any]:
    """Ortak katalog: web ve mobil uygulama form ve filtrelerini bu tek cevaptan çizer (kategoriler, rozetler, iller, kurallar).

    Kurallar bölümü (kota, doğrulama, boyut sınırı) ayardan gelir: istemci aynı sayıyı elle yazmak zorunda kalmaz."""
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
