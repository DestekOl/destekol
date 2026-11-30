"""One-time codes: creating, checking and consuming them. Channels: email, phone, edu, reset."""
from __future__ import annotations

from datetime import datetime, timedelta

from api.config.messages import TEXTS
from api.core.clock import from_text, now_text, to_text, utcnow
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.phone import mask_phone
from api.core.security import keyed_hash, random_digits, same_secret
from api.repositories import codes as repo
from api.repositories import users as users_repo
from api.schemas.accounts import CodeSendOut, MeOut, is_verified
from api.services import audit, badges


def _hash(ctx: Ctx, user_id: int, channel: str, code: str) -> str:
    # Bound to user and channel: a leaked row cannot be matched against other rows.
    return keyed_hash(ctx.settings.secret_key, f"code:{user_id}:{channel}:{code}")


def seconds_until_resend(ctx: Ctx, user_id: int, channel: str) -> int:
    last = repo.last_created_at(ctx.conn, user_id, channel)
    if last is None:
        return 0
    elapsed = (utcnow() - from_text(last)).total_seconds()
    return max(0, int(ctx.settings.code_resend_seconds - elapsed) + 1) if elapsed < ctx.settings.code_resend_seconds else 0


def issue(ctx: Ctx, user_id: int, channel: str, target: str) -> tuple[str, datetime]:
    """Creates a fresh code; older ones for the channel stop working."""
    code = random_digits(ctx.settings.code_length)
    expires = utcnow() + timedelta(minutes=ctx.settings.code_ttl_minutes)
    with transaction(ctx.conn):
        repo.consume_all(ctx.conn, user_id, channel, now_text())
        repo.create(ctx.conn, user_id=user_id, channel=channel, target=target,
                    code_hash=_hash(ctx, user_id, channel, code), expires_at=to_text(expires))
    return code, expires


def redeem(ctx: Ctx, user_id: int, channel: str, code: str) -> dict:
    """Consumes the active code or raises. A wrong attempt is committed before raising, so it always counts."""
    settings = ctx.settings
    error: AppError | None = None
    with transaction(ctx.conn):
        record = repo.active(ctx.conn, user_id, channel)
        if record is None or record["expires_at"] <= now_text():
            error = AppError("verify.no_active_code", 400)
        elif record["attempts"] >= settings.code_max_attempts:
            error = AppError("verify.too_many_attempts", 429)
        elif not same_secret(_hash(ctx, user_id, channel, code.strip()), record["code_hash"]):
            repo.add_attempt(ctx.conn, record["id"])
            error = AppError("verify.wrong_code", 400, left=settings.code_max_attempts - record["attempts"] - 1)
        else:
            repo.consume_all(ctx.conn, user_id, channel, now_text())
    if error:
        raise error
    return record


def code_text(ctx: Ctx, code: str) -> str:
    return TEXTS["code.body"].format(code=code, minutes=ctx.settings.code_ttl_minutes)


def _target(ctx: Ctx, user: dict, channel: str, edu_email: str | None) -> str:
    if channel != "edu":
        return user[channel]
    if not edu_email:
        raise AppError("verify.edu_email_required", 422)
    email = edu_email.lower()
    if not email.endswith(ctx.settings.edu_suffixes):
        raise AppError("verify.not_edu", 422)
    if users_repo.edu_email_taken(ctx.conn, email, user["id"]):
        raise AppError("verify.edu_taken", 409)
    return email


def send(ctx: Ctx, user: dict, channel: str, edu_email: str | None) -> CodeSendOut:
    if channel != "edu" and is_verified(user, channel):
        raise AppError("verify.already", 409)
    target = _target(ctx, user, channel, edu_email)
    wait = seconds_until_resend(ctx, user["id"], channel)
    if wait:
        raise AppError("verify.too_soon", 429, seconds=wait)
    code, expires = issue(ctx, user["id"], channel, target)
    if channel == "phone":
        ctx.services.sms.send(target, code_text(ctx, code))
    else:
        ctx.services.mailer.send(target, TEXTS["code.subject"], code_text(ctx, code))
    return CodeSendOut(sent_to=mask_phone(target) if channel == "phone" else target, expires_at=expires,
                       dev_code=code if ctx.settings.is_local else None)


def confirm(ctx: Ctx, user: dict, channel: str, code: str) -> MeOut:
    record = redeem(ctx, user["id"], channel, code)
    with transaction(ctx.conn):
        current = users_repo.get(ctx.conn, user["id"])
        # The contact may have been changed after the code was sent; then the code proves nothing.
        if channel != "edu" and record["target"] != current[channel]:
            raise AppError("verify.no_active_code", 400)
        values = {f"{channel}_verified_at": now_text()}
        if channel == "edu":
            values["edu_email"] = record["target"]
        users_repo.update(ctx.conn, user["id"], **values)
        badges.evaluate(ctx, user["id"])
        audit.record(ctx, user["id"], "user.contact_verified", channel=channel)
    return MeOut.build(users_repo.get(ctx.conn, user["id"]), ctx.settings)
