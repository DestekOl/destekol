"""Yönetici moderasyonu: ilan onayı, ilan kaldırma ve süresi dolan ilanları kapatan periyodik iş.

Katman: servis. Reddedilen veya kaldırılan ilandaki bekleyen talepler kapatılır, sahibine gerekçeli bildirim gider ve her karar
denetim kaydına yazılır. expire_due her dakika api/main.py içindeki bakım döngüsünden çağrılır.
"""
from __future__ import annotations

from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.repositories import listings as repo
from api.schemas.listings import ListingOut
from api.services import audit, listings, requests
from api.services.notifications import notify


def search(ctx: Ctx, admin: dict, review_status: str | None, status: str | None, q: str | None) -> list[ListingOut]:
    """Yönetici ilan araması: onay ve yaşam durumuna, başlığa göre."""
    return listings.out_many(ctx, repo.admin_search(ctx.conn, review_status, status, q), admin)


def review(ctx: Ctx, admin: dict, listing_id: int, approve: bool, note: str | None) -> ListingOut:
    """İlanı onaylar veya reddeder. Reddedilen ilandaki bekleyen talepler kapanır, sahibine bildirim gider."""
    # Reddetmek bir kişinin emeğini geri çevirmektir, gerekçe şarttır (sahibine bildirimde gösterilir).
    if not approve and not note:
        raise AppError("listing.review_note_required", 422)
    with transaction(ctx.conn):
        listing = listings.get(ctx, listing_id)
        # Yalnız onay bekleyen ve hâlâ açık ilan incelenir. İki yönetici aynı ilana aynı anda karar veremez.
        if listing["review_status"] != "PENDING" or listing["status"] not in ("ACTIVE", "EXHAUSTED"):
            raise AppError("listing.not_pending_review", 409)
        repo.update(ctx.conn, listing_id, review_status="APPROVED" if approve else "REJECTED", review_note=note,
                    reviewed_by=admin["id"], reviewed_at=now_text())
        if not approve:
            requests.end_pending(ctx, listing_id, "LISTING_REJECTED")
        kind = "listing.approved" if approve else "listing.rejected"
        notify(ctx, listing["owner_id"], kind, ("listing", listing_id), title=listing["title"], note=note)
        audit.record(ctx, admin["id"], kind, listing_id=listing_id, note=note)
    return listings.out(ctx, listing_id, admin)


def remove(ctx: Ctx, admin: dict, listing_id: int, reason: str) -> ListingOut:
    """Yönetici ilanı kaldırır (gerekçeyle). Zaten kaldırılmış ilan için 409 verir."""
    with transaction(ctx.conn):
        if listings.get(ctx, listing_id)["status"] == "REMOVED":
            raise AppError("listing.already_removed", 409)
        _remove(ctx, listing_id, admin["id"], reason)
    return listings.out(ctx, listing_id, admin)


def _remove(ctx: Ctx, listing_id: int, actor_id: int, reason: str) -> None:
    """İlanı kaldırır: bekleyen talepler reddedilir, onaylı anlaşmalar iptal edilir. Sahibi başkasıysa bildirim gider."""
    listing = listings.get(ctx, listing_id)
    listings.end(ctx, listing_id, "REMOVED", reason)
    requests.end_all(ctx, listing_id, "LISTING_REMOVED", actor_id)
    if listing["owner_id"] != actor_id:
        notify(ctx, listing["owner_id"], "listing.removed", ("listing", listing_id), title=listing["title"],
               reason=reason)
    audit.record(ctx, actor_id, "listing.removed", listing_id=listing_id, reason=reason)


def remove_all_of_user(ctx: Ctx, user_id: int, actor_id: int, reason: str) -> None:
    """Kişinin bütün açık ilanlarını (ve teslimi süren kapanmış ilanlarını) kaldırır. Hesap askıya alınırken veya kapatılırken kullanılır."""
    for listing in repo.for_owner(ctx.conn, user_id, None):
        if listing["status"] in ("ACTIVE", "EXHAUSTED") or requests.has_open(ctx, listing["id"]):
            _remove(ctx, listing["id"], actor_id, reason)


def expire_due(ctx: Ctx) -> int:
    """Süresi dolan ilanları EXPIRED yapar ve bekleyen taleplerini reddeder. Kapatılan ilan sayısını döndürür."""
    with transaction(ctx.conn):
        due = repo.due_ids(ctx.conn, now_text())
        for listing_id in due:
            listings.end(ctx, listing_id, "EXPIRED", None)
            requests.end_pending(ctx, listing_id, "LISTING_EXPIRED")
    return len(due)
