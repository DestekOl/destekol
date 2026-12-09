"""Yönetici uç noktaları: pano, denetim kaydı, kullanıcı, ilan, kategori, güvenli nokta ve şikayet yönetimi.

Katman: router. Hepsi /admin önekindedir ve AdminDep ile yalnız yönetici rolüne açıktır (diğerleri 403 alır).
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Query

from api.routers.deps import AdminDep, CtxDep
from api.schemas.accounts import AdminUserOut, IdentityReviewIn, RoleChangeIn, StatusChangeIn
from api.schemas.common import AccountStatus, IdentityStatus, ListingStatus, ReviewStatus
from api.schemas.listings import CategoryIn, CategoryOut, ListingOut, QuotaLimitsIn, QuotaLimitsOut, RemoveIn, ReviewIn
from api.schemas.requests import SafePointIn, SafePointOut
from api.schemas.trust import AuditOut, ReportOut, ReportResolveIn
from api.services import audit, categories, identity, meetings, moderation, quota, roles, trust

# prefix ve tags bütün yollara uygulanır: /api/v1/admin/... ve belgede "admin" grubu.
router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview")
def overview(ctx: CtxDep, admin: AdminDep) -> dict[str, Any]:
    """Pano özeti: kullanıcı, ilan, talep, teslim ve açık şikayet sayıları."""
    return audit.overview(ctx)


@router.get("/audit", response_model=list[AuditOut])
def audit_log(ctx: CtxDep, admin: AdminDep, action: str | None = None, limit: int = Query(default=100, ge=1, le=500)):
    """Denetim kaydı: kim, ne zaman, ne yaptı. En yeni üstte, isteğe bağlı olay türüne göre süzülür."""
    return audit.recent(ctx, action, limit)


# --- kullanıcılar ---

@router.get("/users", response_model=list[AdminUserOut])
def users(ctx: CtxDep, admin: AdminDep, q: str | None = None, status: AccountStatus | None = None,
          identity_status: IdentityStatus | None = None):
    """Kullanıcı araması (ad, e-posta, telefon) ve hesap veya kimlik durumuna göre süzme."""
    return identity.search(ctx, q, status, identity_status)


@router.post("/users/{user_id}/status", response_model=AdminUserOut)
def set_user_status(user_id: int, data: StatusChangeIn, ctx: CtxDep, admin: AdminDep):
    """Hesabı askıya alır veya yeniden açar. Askıda oturumlar iptal edilir, ilanlar ve talepler kapatılır."""
    return identity.set_status(ctx, admin, user_id, data)


@router.post("/users/{user_id}/role", response_model=AdminUserOut)
def set_user_role(user_id: int, data: RoleChangeIn, ctx: CtxDep, admin: AdminDep):
    """Kullanıcıya ADMIN verir (role=ADMIN) veya alır (role=USER). Son etkin yönetici ve kendi yetkin kaldırılamaz. Denetim kaydı tutulur."""
    return roles.set_role(ctx, admin, user_id, data.role)


@router.post("/identity/{user_id}/review", response_model=AdminUserOut)
def review_identity(user_id: int, data: IdentityReviewIn, ctx: CtxDep, admin: AdminDep):
    """Bekleyen kimlik başvurusunu onaylar veya reddeder. Onay kotayı artırır ve rozet kazandırır."""
    return identity.review(ctx, admin, user_id, data)


# --- haftalık limitler ---

@router.get("/quota-limits", response_model=QuotaLimitsOut)
def quota_limits(ctx: CtxDep, admin: AdminDep):
    """Haftalık limit matrisi (hesap türü x bağış/isteme; boş değer sınırsız) ve kimlik onayı bonusu."""
    return quota.settings_view(ctx)


@router.put("/quota-limits", response_model=QuotaLimitsOut)
def update_quota_limits(data: QuotaLimitsIn, ctx: CtxDep, admin: AdminDep):
    """Gönderilen limit hücrelerini ve kimlik bonusunu günceller (0 kapalı, boş sınırsız). Denetim kaydı tutulur."""
    return quota.update_settings(ctx, admin, data)


# --- ilanlar ---

@router.get("/listings", response_model=list[ListingOut])
def admin_listings(ctx: CtxDep, admin: AdminDep, review_status: ReviewStatus | None = None,
                   status: ListingStatus | None = None, q: str | None = None):
    """İlanlar, onay durumu (PENDING gibi) ve yaşam durumuna göre süzülür. İnceleme kuyruğu için kullanılır."""
    return moderation.search(ctx, admin, review_status, status, q)


@router.post("/listings/{listing_id}/review", response_model=ListingOut)
def review_listing(listing_id: int, data: ReviewIn, ctx: CtxDep, admin: AdminDep):
    """İlanı onaylar veya reddeder. Reddederken gerekçe zorunludur ve ilan sahibine bildirilir."""
    return moderation.review(ctx, admin, listing_id, data.decision == "APPROVE", data.note)


@router.post("/listings/{listing_id}/remove", response_model=ListingOut)
def remove_listing(listing_id: int, data: RemoveIn, ctx: CtxDep, admin: AdminDep):
    """İlanı kaldırır: bekleyen talepler reddedilir, onaylı anlaşmalar iptal edilir, sahibi gerekçeyle bilgilendirilir."""
    return moderation.remove(ctx, admin, listing_id, data.reason)


# --- kategoriler ---

@router.get("/categories", response_model=list[CategoryOut])
def admin_categories(ctx: CtxDep, admin: AdminDep):
    """Pasifler dahil bütün kategoriler."""
    return categories.all_rows(ctx, include_inactive=True)


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryIn, ctx: CtxDep, admin: AdminDep):
    """Yeni kategori ekler. Kod ve ad tekil olmalıdır."""
    return categories.save(ctx, admin, data)


@router.put("/categories/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, data: CategoryIn, ctx: CtxDep, admin: AdminDep):
    """Kategoriyi günceller (pasife almak için active=false)."""
    return categories.save(ctx, admin, data, category_id)


# --- güvenli noktalar ---

@router.get("/safe-points", response_model=list[SafePointOut])
def admin_safe_points(ctx: CtxDep, admin: AdminDep, city: str | None = None):
    """Pasifler dahil bütün güvenli noktalar."""
    return meetings.safe_points(ctx, city, include_inactive=True)


@router.post("/safe-points", response_model=SafePointOut, status_code=201)
def create_safe_point(data: SafePointIn, ctx: CtxDep, admin: AdminDep):
    """Yeni güvenli buluşma noktası ekler."""
    return meetings.save_safe_point(ctx, admin, data)


@router.put("/safe-points/{point_id}", response_model=SafePointOut)
def update_safe_point(point_id: int, data: SafePointIn, ctx: CtxDep, admin: AdminDep):
    """Güvenli noktayı günceller (kapatmak için active=false, silinmez)."""
    return meetings.save_safe_point(ctx, admin, data, point_id)


# --- şikayetler ---

@router.get("/reports", response_model=list[ReportOut])
def reports(ctx: CtxDep, admin: AdminDep, status: Literal["OPEN", "RESOLVED", "DISMISSED"] | None = None):
    """Şikayet kuyruğu. Çok kişi tarafından şikayet edilen kullanıcılar üstte gelir."""
    return trust.reports(ctx, status)


@router.post("/reports/{report_id}/resolve", response_model=ReportOut)
def resolve_report(report_id: int, data: ReportResolveIn, ctx: CtxDep, admin: AdminDep):
    """Şikayeti çözer veya reddeder (not zorunlu). Şikayet eden kişiye bildirim gider."""
    return trust.resolve(ctx, admin, report_id, data.status, data.note)
