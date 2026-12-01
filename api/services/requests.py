"""Talep servisi: talep oluşturma, yanıtlama, iptal ve listeleme.

Katman: servis (iş kuralları). Talep durumları: PENDING -> APPROVED veya REJECTED veya CANCELLED, APPROVED -> DELIVERED
veya CANCELLED. Geçişlerin yasal olup olmadığını ayrıca veritabanı trigger'ları denetler (0007). Veren ve alan ilanın
türüne göre değişir: bağış ilanında sahip verendir, ihtiyaç ilanında sahip alandır.
"""
from __future__ import annotations

from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.security import random_digits, random_token
from api.repositories import handovers as handovers_repo
from api.repositories import listings as listings_repo
from api.repositories import meetings as meetings_repo
from api.repositories import messages as messages_repo
from api.repositories import requests as repo
from api.schemas.requests import RequestIn, RequestOut
from api.services import audit, quota
from api.services.notifications import notify

# Teslim PIN'inin hane sayısı. Handovers tablosundaki CHECK de 6 hane ister, ikisi birlikte değişmelidir.
PIN_LENGTH = 6


def other_party(row: dict, user_id: int) -> int:
    """Taleptaki karşı tarafın kullanıcı id'si."""
    return row["receiver_id"] if user_id == row["giver_id"] else row["giver_id"]


def get_for_party(ctx: Ctx, user: dict, request_id: int) -> dict:
    """Talebi getirir. Yalnız talebin iki tarafı (veren ve alan) erişebilir, başkası 404 alır."""
    row = repo.get(ctx.conn, request_id)
    # 403 yerine 404: yabancı kişi talebin var olduğunu öğrenmemeli.
    if row is None or user["id"] not in (row["giver_id"], row["receiver_id"]):
        raise AppError("request.not_found", 404)
    return row


def out_many(ctx: Ctx, user: dict, rows: list[dict]) -> list[RequestOut]:
    """Talep satırlarını cevaba çevirir. Okunmamış mesaj sayıları ve güvenli noktalar toplu çekilir."""
    unread = messages_repo.unread_counts(ctx.conn, user["id"], [r["id"] for r in rows])
    point_ids = {r["safe_point_id"] for r in rows if r["safe_point_id"]}
    points = {point_id: meetings_repo.safe_point(ctx.conn, point_id) for point_id in point_ids}
    return [RequestOut.build(r, user["id"], unread.get(r["id"], 0), points.get(r["safe_point_id"])) for r in rows]


def out(ctx: Ctx, user: dict, request_id: int) -> RequestOut:
    """Tek talebin cevabı."""
    return out_many(ctx, user, [get_for_party(ctx, user, request_id)])[0]


def for_user(ctx: Ctx, user: dict, direction: str, scope: str, listing_id: int | None) -> list[RequestOut]:
    """Kişinin talepleri (gönderdiği, gelen veya ikisi; açık, geçmiş veya hepsi)."""
    return out_many(ctx, user, repo.for_user(ctx.conn, user["id"], direction, scope, listing_id))


def mine_for_listing(ctx: Ctx, user: dict, listing_id: int) -> RequestOut | None:
    """Kişinin bu ilana yaptığı son talep, yoksa None."""
    row = repo.latest_of(ctx.conn, user["id"], listing_id)
    return out_many(ctx, user, [row])[0] if row else None


def create(ctx: Ctx, user: dict, listing_id: int, data: RequestIn) -> RequestOut:
    """Talep oluşturur. Kendi ilanı, stok ve ilanın uygunluğu trigger'da, tekrar talep indekste, bekleyen üst sınırı burada denetlenir."""
    with transaction(ctx.conn):
        listing = listings_repo.get(ctx.conn, listing_id)
        if listing is None or listing["status"] == "REMOVED":
            raise AppError("listing.not_found", 404)
        # Sahiplik, uygunluk ve stok trg_requests_insert_guard trigger'ı tarafından denetlenir.
        request_id = repo.create(ctx.conn, listing_id=listing_id, requester_id=user["id"], quantity=data.quantity,
                                 note=data.note.strip())
        if repo.pending_count(ctx.conn, listing_id) > ctx.settings.max_pending_per_listing:
            raise AppError("request.too_many_pending", 409)
        # Yalnız bir eşya istemek kotadan düşer. Başkasının ihtiyacına destek olmak her zaman serbesttir.
        if listing["kind"] == "OFFER":
            quota.consume(ctx, user, "REQUEST", request_id)
        kind = "request.received_offer" if listing["kind"] == "OFFER" else "request.received_need"
        notify(ctx, listing["owner_id"], kind, ("request", request_id), title=listing["title"])
        audit.record(ctx, user["id"], "request.created", request_id=request_id, listing_id=listing_id,
                     quantity=data.quantity)
    return out(ctx, user, request_id)


def decide(ctx: Ctx, owner: dict, request_id: int, approve: bool) -> RequestOut:
    """İlan sahibi talebi kabul veya reddeder. Kabulde stok ayrılır ve teslim kodu (QR ve PIN) üretilir."""
    with transaction(ctx.conn):
        row = get_for_party(ctx, owner, request_id)
        if row["owner_id"] != owner["id"]:
            raise AppError("request.not_owner", 403)
        if row["status"] != "PENDING":
            raise AppError("request.not_pending", 409)
        if approve:
            # Stok denetimi ve ayırma aynı işlemde trigger'larla yapılır (trg_requests_approve_guard, trg_stock_reserve).
            repo.set_status(ctx.conn, request_id, "APPROVED", decided_at=now_text())
            handovers_repo.create(ctx.conn, request_id, random_token(), random_digits(PIN_LENGTH))
        else:
            repo.set_status(ctx.conn, request_id, "REJECTED", status_reason="OWNER", decided_at=now_text())
        notify(ctx, row["requester_id"], "request.approved" if approve else "request.rejected",
               ("request", request_id), title=row["listing_title"])
        audit.record(ctx, owner["id"], "request.approved" if approve else "request.rejected", request_id=request_id)
    return out(ctx, owner, request_id)


def cancel(ctx: Ctx, user: dict, request_id: int) -> RequestOut:
    """Talebi iptal eder. Bekleyen talebi yalnız isteyen iptal edebilir. Onaylıyı iki taraf da iptal edebilir, stok geri döner."""
    with transaction(ctx.conn):
        row = get_for_party(ctx, user, request_id)
        if row["status"] not in ("PENDING", "APPROVED"):
            raise AppError("request.not_cancellable", 409)
        if row["status"] == "PENDING" and user["id"] != row["requester_id"]:
            # İlan sahibi bekleyen talebe iptalle değil karar (kabul veya ret) ile yanıt verir.
            raise AppError("request.use_decision", 409)
        _cancel(ctx, row, "CANCELLED_BY_USER", user["id"])
    return out(ctx, user, request_id)


def _cancel(ctx: Ctx, row: dict, reason: str, actor_id: int) -> None:
    """Talebi iptal durumuna alır, işlemi yapmayan tarafa bildirim gönderir ve denetim kaydı yazar."""
    repo.set_status(ctx.conn, row["id"], "CANCELLED", status_reason=reason, cancelled_by=actor_id)
    for user_id in {row["giver_id"], row["receiver_id"]} - {actor_id}:
        notify(ctx, user_id, "request.cancelled", ("request", row["id"]), title=row["listing_title"])
    audit.record(ctx, actor_id, "request.cancelled", request_id=row["id"], reason=reason)


def has_open(ctx: Ctx, listing_id: int) -> bool:
    """İlanda açık (bekleyen veya onaylı) talep var mı?"""
    return bool(repo.open_for_listing(ctx.conn, listing_id))


def end_pending(ctx: Ctx, listing_id: int, reason: str) -> None:
    """İlan artık talep almıyor: bekleyen talepler reddedilir, yapılmış anlaşmalar (APPROVED) geçerli kalır."""
    for row in repo.open_for_listing(ctx.conn, listing_id):
        if row["status"] == "PENDING":
            repo.set_status(ctx.conn, row["id"], "REJECTED", status_reason=reason, decided_at=now_text())
            notify(ctx, row["requester_id"], "request.listing_ended", ("listing", listing_id),
                   title=row["listing_title"])


def end_all(ctx: Ctx, listing_id: int, reason: str, actor_id: int) -> None:
    """İlan kaldırıldı: bekleyen talepler reddedilir, anlaşmalar iptal edilir."""
    end_pending(ctx, listing_id, reason)
    for row in repo.open_for_listing(ctx.conn, listing_id):
        _cancel(ctx, row, reason, actor_id)


def end_all_of_requester(ctx: Ctx, user_id: int, actor_id: int) -> None:
    """Kişinin gönderdiği bütün açık talepleri iptal eder (hesap kapatılırken veya askıya alınırken)."""
    for row in repo.open_by_requester(ctx.conn, user_id):
        _cancel(ctx, row, "ACCOUNT_CLOSED", actor_id)
