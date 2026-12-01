"""Kimlik başvurusu servisi ve yöneticinin hesap işlemleri.

Katman: servis. T.C. numarası doğrulanır (sağlama toplamı), yalnız özeti ve maskesi saklanır, başvuruyu bir yönetici inceler.
Onaylanan kimlik haftalık kotayı artırır ve rozet kazandırır. Yönetici aynı zamanda hesabı askıya alıp açabilir.
"""
from __future__ import annotations

from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.security import keyed_hash
from api.core.tckn import is_valid_tckn, mask_tckn
from api.repositories import users as repo
from api.repositories import verifications as verifications_repo
from api.schemas.accounts import IdentityIn, IdentityReviewIn, StatusChangeIn
from api.services import accounts, audit, badges
from api.services.notifications import notify


def submit(ctx: Ctx, user: dict, data: IdentityIn) -> None:
    """Kimlik başvurusunu kaydeder (PENDING). Numaranın özeti tekil olduğu için aynı kimlikle ikinci hesap açılamaz."""
    if user["identity_status"] in ("PENDING", "APPROVED"):
        raise AppError("identity.already_submitted", 409)
    if not is_valid_tckn(data.tckn):
        raise AppError("identity.invalid_tckn", 422)
    with transaction(ctx.conn):
        verifications_repo.add_application(
            ctx.conn, user_id=user["id"], tc_hash=keyed_hash(ctx.settings.identity_pepper, data.tckn),
            tc_masked=mask_tckn(data.tckn), full_name=f"{data.first_name} {data.last_name}",
            birth_year=data.birth_year, submitted_at=now_text())
        audit.record(ctx, user["id"], "identity.submitted")


def get_user(ctx: Ctx, user_id: int) -> dict:
    """Kullanıcıyı getirir. Silinmiş hesaplar yok sayılır (404)."""
    user = repo.get(ctx.conn, user_id)
    if user is None or user["status"] == "DELETED":
        raise AppError("user.not_found", 404)
    return user


def search(ctx: Ctx, q: str | None, status: str | None, identity: str | None) -> list[dict]:
    """Yönetici kullanıcı araması."""
    return repo.search(ctx.conn, q, status, identity)


def review(ctx: Ctx, admin: dict, user_id: int, data: IdentityReviewIn) -> dict:
    """Yönetici kimlik başvurusunu onaylar veya reddeder. Kullanıcıya bildirim gider, rozet hesaplanır."""
    approve = data.decision == "APPROVE"
    with transaction(ctx.conn):
        get_user(ctx, user_id)
        application = verifications_repo.pending_application(ctx.conn, user_id)
        if application is None:
            raise AppError("identity.not_pending", 409)
        values = {"status": "APPROVED" if approve else "REJECTED", "note": data.note,
                  "reviewed_by": admin["id"], "reviewed_at": now_text()}
        if not approve:
            # Reddedilen numara serbest bırakılır: gerçek sahibi başka bir hesapla yine başvurabilsin (biri onun kimliğini kullanmış olabilir).
            values["tc_hash"] = None
        verifications_repo.close_application(ctx.conn, application["id"], **values)
        notify(ctx, user_id, "identity.approved" if approve else "identity.rejected", ("verify", user_id),
               note=data.note or "-")
        badges.evaluate(ctx, user_id)
        audit.record(ctx, admin["id"], "identity.reviewed", user_id=user_id, approved=approve, note=data.note)
    return repo.get(ctx.conn, user_id)


def set_status(ctx: Ctx, admin: dict, user_id: int, data: StatusChangeIn) -> dict:
    """Yönetici hesabı askıya alır veya yeniden açar. Askıda oturumlar iptal edilir, ilanlar ve talepler kapatılır. Yönetici hesabı değiştirilemez."""
    with transaction(ctx.conn):
        user = get_user(ctx, user_id)
        if user["role"] == "ADMIN":
            raise AppError("user.cannot_change_admin", 409)
        repo.update(ctx.conn, user_id, status=data.status, status_reason=data.reason)
        if data.status == "SUSPENDED":
            repo.revoke_tokens(ctx.conn, user_id)
            accounts.leave_platform(ctx, user_id, admin["id"], "listing.removed_suspended")
        audit.record(ctx, admin["id"], "user.status_changed", user_id=user_id, status=data.status, reason=data.reason)
    return repo.get(ctx.conn, user_id)
