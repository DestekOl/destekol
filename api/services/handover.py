"""Delivery by QR or PIN. The receiver shows the code, the giver scans or types it."""
from __future__ import annotations

from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.qr import parse_payload, qr_payload, render_svg
from api.core.security import same_secret
from api.repositories import handovers as repo
from api.repositories import requests as requests_repo
from api.schemas.requests import HandoverOut, RequestOut
from api.services import audit, badges, requests
from api.services.notifications import notify


def view(ctx: Ctx, user: dict, request_id: int) -> HandoverOut:
    row = requests.get_for_party(ctx, user, request_id)
    if user["id"] != row["receiver_id"]:
        raise AppError("handover.receiver_only", 403)
    code = repo.get(ctx.conn, request_id)
    if row["status"] != "APPROVED" or code is None:
        raise AppError("handover.not_ready", 409)
    payload = qr_payload(code["token"])
    return HandoverOut(payload=payload, pin=code["pin"], qr_svg=render_svg(payload))


def _find(ctx: Ctx, giver: dict, value: str, request_id: int | None) -> dict | None:
    # Candidates are compared in constant time; the secret is never used as a SQL filter. The short PIN only
    # counts together with a request id, so it can never complete a different request by coincidence.
    for row in requests_repo.approved_for_giver(ctx.conn, giver["id"], request_id):
        code = repo.get(ctx.conn, row["id"])
        if code and (same_secret(value, code["token"])
                     or (request_id is not None and same_secret(value, code["pin"]))):
            return row
    return None


def complete(ctx: Ctx, giver: dict, code: str, request_id: int | None) -> RequestOut:
    limiter, key = ctx.services.handover_limiter, f"giver:{giver['id']}"
    wait = limiter.retry_after(key)
    if wait:
        raise AppError("handover.locked", 429, seconds=wait)
    with transaction(ctx.conn):
        row = _find(ctx, giver, parse_payload(code), request_id)
        if row is None:
            limiter.record_failure(key)
            raise AppError("handover.invalid_code", 400)
        now = now_text()
        repo.mark_used(ctx.conn, row["id"], now)
        # Triggers add points and counters, finish the meeting and complete an exhausted listing.
        requests_repo.set_status(ctx.conn, row["id"], "DELIVERED", delivered_at=now)
        if requests_repo.get(ctx.conn, row["id"])["listing_status"] == "COMPLETED":
            requests.end_pending(ctx, row["listing_id"], "LISTING_COMPLETED")
        for user_id in (row["giver_id"], row["receiver_id"]):
            notify(ctx, user_id, "request.delivered", ("request", row["id"]), title=row["listing_title"])
        badges.evaluate(ctx, row["giver_id"])
        audit.record(ctx, giver["id"], "request.delivered", request_id=row["id"], quantity=row["quantity"])
    limiter.reset(key)
    return requests.out(ctx, giver, row["id"])
