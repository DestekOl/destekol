"""Teslim servisi: QR veya PIN ile teslim doğrulama. Alan kodu gösterir, veren okutur veya yazar.

Katman: servis. Neden kod: bağışın gerçekten elden teslim edildiğinin kanıtı olmadan puan ve rozet verilmez, ayrıca
"teslim ettim" diye tek taraflı iddia edilemez. Teslim kodu doğru girilmeden talep DELIVERED olamaz (trigger ister).
Kaba kuvvet denemesi hız sınırlayıcıyla engellenir.
"""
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
    """Alan kişiye QR ve PIN'i gösterir. Yalnız alan görebilir, veren göremez (kodu kendisi yazıp teslim etmiş olmasın diye)."""
    row = requests.get_for_party(ctx, user, request_id)
    if user["id"] != row["receiver_id"]:
        raise AppError("handover.receiver_only", 403)
    code = repo.get(ctx.conn, request_id)
    if row["status"] != "APPROVED" or code is None:
        raise AppError("handover.not_ready", 409)
    payload = qr_payload(code["token"])
    return HandoverOut(payload=payload, pin=code["pin"], qr_svg=render_svg(payload))


def _find(ctx: Ctx, giver: dict, value: str, request_id: int | None) -> dict | None:
    """Verenin onaylı taleplerinden, girilen koda (QR anahtarı veya PIN) uyanı bulur, yoksa None."""
    # Adaylar sabit sürede karşılaştırılır, gizli kod hiçbir zaman SQL süzgeci olarak kullanılmaz (süre farkından sızmasın).
    # Kısa PIN yalnız talep numarasıyla birlikte geçerlidir: tesadüfen başka bir talebi tamamlayamaz.
    for row in requests_repo.approved_for_giver(ctx.conn, giver["id"], request_id):
        code = repo.get(ctx.conn, row["id"])
        if code and (same_secret(value, code["token"])
                     or (request_id is not None and same_secret(value, code["pin"]))):
            return row
    return None


def complete(ctx: Ctx, giver: dict, code: str, request_id: int | None) -> RequestOut:
    """Veren kodu girince teslimi tamamlar. Yanlış kod hız sınırlayıcıya sayılır, doğru kod sayacı sıfırlar."""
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
        # Trigger'lar puanı ve sayaçları artırır, buluşmayı bitirir ve stoğu tükenmiş ilanı tamamlar.
        requests_repo.set_status(ctx.conn, row["id"], "DELIVERED", delivered_at=now)
        if requests_repo.get(ctx.conn, row["id"])["listing_status"] == "COMPLETED":
            requests.end_pending(ctx, row["listing_id"], "LISTING_COMPLETED")
        for user_id in (row["giver_id"], row["receiver_id"]):
            notify(ctx, user_id, "request.delivered", ("request", row["id"]), title=row["listing_title"])
        badges.evaluate(ctx, row["giver_id"])
        audit.record(ctx, giver["id"], "request.delivered", request_id=row["id"], quantity=row["quantity"])
    limiter.reset(key)
    return requests.out(ctx, giver, row["id"])
