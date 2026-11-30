"""T.C. identity applications and admin actions on accounts."""
from __future__ import annotations

from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.security import keyed_hash
from api.core.tckn import is_valid_tckn, mask_tckn
from api.repositories import users as repo
from api.schemas.accounts import IdentityIn, IdentityReviewIn, StatusChangeIn
from api.services import accounts, audit, badges
from api.services.notifications import notify


def submit(ctx: Ctx, user: dict, data: IdentityIn) -> None:
    if user["identity_status"] in ("PENDING", "APPROVED"):
        raise AppError("identity.already_submitted", 409)
    if not is_valid_tckn(data.tckn):
        raise AppError("identity.invalid_tckn", 422)
    with transaction(ctx.conn):
        repo.update(ctx.conn, user["id"], tc_hash=keyed_hash(ctx.settings.identity_pepper, data.tckn),
                    tc_masked=mask_tckn(data.tckn), identity_name=f"{data.first_name} {data.last_name}",
                    birth_year=data.birth_year, identity_status="PENDING", identity_note=None,
                    identity_submitted_at=now_text())
        audit.record(ctx, user["id"], "identity.submitted")


def get_user(ctx: Ctx, user_id: int) -> dict:
    user = repo.get(ctx.conn, user_id)
    if user is None or user["status"] == "DELETED":
        raise AppError("user.not_found", 404)
    return user


def search(ctx: Ctx, q: str | None, status: str | None, identity: str | None) -> list[dict]:
    return repo.search(ctx.conn, q, status, identity)


def review(ctx: Ctx, admin: dict, user_id: int, data: IdentityReviewIn) -> dict:
    approve = data.decision == "APPROVE"
    with transaction(ctx.conn):
        user = get_user(ctx, user_id)
        if user["identity_status"] != "PENDING":
            raise AppError("identity.not_pending", 409)
        values = {"identity_status": "APPROVED" if approve else "REJECTED", "identity_note": data.note}
        if not approve:
            # A rejected number is released so the rightful owner can still use it.
            values["tc_hash"] = None
        repo.update(ctx.conn, user_id, **values)
        notify(ctx, user_id, "identity.approved" if approve else "identity.rejected", ("verify", user_id),
               note=data.note or "-")
        badges.evaluate(ctx, user_id)
        audit.record(ctx, admin["id"], "identity.reviewed", user_id=user_id, approved=approve, note=data.note)
    return repo.get(ctx.conn, user_id)


def set_status(ctx: Ctx, admin: dict, user_id: int, data: StatusChangeIn) -> dict:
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
