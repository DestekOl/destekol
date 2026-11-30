from __future__ import annotations

from api.config.messages import TEXTS
from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.phone import normalize_tr_mobile
from api.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from api.repositories import addresses as addresses_repo
from api.repositories import codes as codes_repo
from api.repositories import notifications as notifications_repo
from api.repositories import users as repo
from api.schemas.accounts import MeOut, PasswordChange, PasswordReset, ProfileUpdate, RegisterIn, TokenOut
from api.services import audit, moderation, photos, requests, verification
from api.services.notifications import notify

RESET_CHANNEL = "reset"


def me(ctx: Ctx, user_id: int) -> MeOut:
    return MeOut.build(repo.get(ctx.conn, user_id), ctx.settings)


def _token(ctx: Ctx, user_id: int) -> TokenOut:
    user = repo.get(ctx.conn, user_id)
    token = create_access_token(ctx.settings.secret_key, user, ctx.settings.token_ttl_minutes)
    return TokenOut(access_token=token, user=MeOut.build(user, ctx.settings))


def _phone(raw: str) -> str:
    phone = normalize_tr_mobile(raw)
    if phone is None:
        raise AppError("phone.invalid", 422)
    return phone


def register(ctx: Ctx, data: RegisterIn) -> TokenOut:
    if not data.kvkk_consent:
        raise AppError("auth.kvkk_required", 422)
    is_organization = data.account_type == "ORGANIZATION"
    if is_organization and not data.organization_name:
        raise AppError("auth.organization_name_required", 422)
    with transaction(ctx.conn):
        user_id = repo.create(
            ctx.conn, account_type=data.account_type,
            organization_name=data.organization_name if is_organization else None,
            first_name=data.first_name, last_name=data.last_name, email=data.email.lower(), phone=_phone(data.phone),
            password_hash=hash_password(data.password), kvkk_accepted_at=now_text())
        notify(ctx, user_id, "user.welcome", ("verify", user_id))
        audit.record(ctx, user_id, "user.registered", account_type=data.account_type)
    return _token(ctx, user_id)


def login(ctx: Ctx, email: str, password: str) -> TokenOut:
    email = email.lower()
    limiter, key = ctx.services.login_limiter, f"{email}|{ctx.ip}"
    wait = limiter.retry_after(key)
    if wait:
        raise AppError("auth.locked", 429, seconds=wait)
    user = repo.by_email(ctx.conn, email)
    valid = verify_password(password, user["password_hash"] if user else DUMMY_HASH)
    # Same error for "no such user" and "wrong password": the response must not reveal which e-mails exist.
    if user is None or not valid:
        limiter.record_failure(key)
        raise AppError("auth.bad_credentials", 401)
    if user["status"] == "SUSPENDED":
        raise AppError("auth.account_suspended", 403)
    limiter.reset(key)
    audit.record(ctx, user["id"], "user.logged_in")
    return _token(ctx, user["id"])


def update_profile(ctx: Ctx, user: dict, data: ProfileUpdate) -> MeOut:
    values = {k: v for k, v in (("first_name", data.first_name), ("last_name", data.last_name)) if v is not None}
    # A new phone or e-mail must be proven again.
    if data.phone is not None and _phone(data.phone) != user["phone"]:
        values |= {"phone": _phone(data.phone), "phone_verified_at": None}
    if data.email is not None and data.email.lower() != user["email"]:
        if not data.current_password:
            raise AppError("auth.current_password_required", 422)
        if not verify_password(data.current_password, user["password_hash"]):
            raise AppError("auth.bad_current_password", 400)
        values |= {"email": data.email.lower(), "email_verified_at": None}
    with transaction(ctx.conn):
        repo.update(ctx.conn, user["id"], **values)
        audit.record(ctx, user["id"], "user.profile_updated", fields=sorted(values))
    return me(ctx, user["id"])


def _set_password(ctx: Ctx, user_id: int, password: str, action: str) -> None:
    with transaction(ctx.conn):
        repo.update(ctx.conn, user_id, password_hash=hash_password(password))
        # Whoever else was signed in with the old password is signed out.
        repo.revoke_tokens(ctx.conn, user_id)
        audit.record(ctx, user_id, action)


def change_password(ctx: Ctx, user: dict, data: PasswordChange) -> TokenOut:
    if not verify_password(data.current_password, user["password_hash"]):
        raise AppError("auth.bad_current_password", 400)
    _set_password(ctx, user["id"], data.new_password, "user.password_changed")
    return _token(ctx, user["id"])


def start_reset(ctx: Ctx, email: str) -> str | None:
    """Returns the code to mail, or None. The caller answers the same way in both cases."""
    user = repo.by_email(ctx.conn, email.lower())
    if user is None or user["status"] != "ACTIVE" or verification.seconds_until_resend(ctx, user["id"], RESET_CHANNEL):
        return None
    code, _ = verification.issue(ctx, user["id"], RESET_CHANNEL, user["email"])
    return code


def finish_reset(ctx: Ctx, data: PasswordReset) -> None:
    user = repo.by_email(ctx.conn, data.email.lower())
    if user is None:
        raise AppError("verify.no_active_code", 400)
    try:
        record = verification.redeem(ctx, user["id"], RESET_CHANNEL, data.code)
    except AppError as exc:
        # One answer for every failure, otherwise the wording would reveal whether the account exists.
        raise AppError("verify.no_active_code", 400) from exc
    if record["target"] != user["email"]:
        raise AppError("verify.no_active_code", 400)
    _set_password(ctx, user["id"], data.new_password, "user.password_reset")


def leave_platform(ctx: Ctx, user_id: int, actor_id: int, reason_key: str) -> None:
    """Ends everything open for an account that is suspended or deleted. Runs inside the caller's transaction."""
    moderation.remove_all_of_user(ctx, user_id, actor_id, TEXTS[reason_key])
    requests.end_all_of_requester(ctx, user_id, actor_id)


def delete_account(ctx: Ctx, user: dict, password: str) -> None:
    """KVKK erasure: personal data goes, finished deliveries stay under an anonymous name."""
    if user["role"] == "ADMIN":
        raise AppError("account.admin_cannot_delete", 409)
    if not verify_password(password, user["password_hash"]):
        raise AppError("auth.bad_current_password", 400)
    user_id = user["id"]
    with transaction(ctx.conn):
        leave_platform(ctx, user_id, user_id, "listing.removed_deleted")
        photo_paths = photos.detach_all(ctx, user_id)
        addresses_repo.delete_all(ctx.conn, user_id)
        codes_repo.delete_for_user(ctx.conn, user_id)
        notifications_repo.delete_all(ctx.conn, user_id)
        repo.revoke_tokens(ctx.conn, user_id)
        repo.update(
            ctx.conn, user_id, account_type="INDIVIDUAL", organization_name=None,
            first_name=TEXTS["account.deleted_first_name"], last_name=TEXTS["account.deleted_last_name"],
            email=f"deleted-{user_id}@deleted.invalid", phone=None, password_hash="deleted", status="DELETED",
            email_verified_at=None, phone_verified_at=None, edu_email=None, edu_verified_at=None,
            identity_status="NONE", identity_name=None, tc_hash=None, tc_masked=None, birth_year=None,
            identity_note=None, identity_submitted_at=None)
        audit.record(ctx, user_id, "user.deleted")
    # Files are removed only after the commit: a rollback must not lose them.
    photos.delete_files(ctx, photo_paths)
