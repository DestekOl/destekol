"""Buluşma servisi: güvenli nokta önerme, buluşma planlama ve gelmedi bildirimi.

Katman: servis. Buluşma yalnız onaylı talepte planlanır (trigger ister). Güvenli noktaları yönetici yönetir.
"""
from __future__ import annotations

from datetime import timedelta

from api.core.clock import from_text, now_text, to_text, utcnow
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.geo import haversine_km, midpoint
from api.repositories import addresses as addresses_repo
from api.repositories import listings as listings_repo
from api.repositories import meetings as repo
from api.repositories import requests as requests_repo
from api.schemas.requests import MeetingIn, RequestOut, SafePointIn, SafePointOut
from api.services import audit, requests
from api.services.notifications import notify


def suggest(ctx: Ctx, user: dict, request_id: int) -> list[SafePointOut]:
    """İki tarafa en uygun güvenli noktaları önerir: iki adresin orta noktasına en yakın aktif noktalar."""
    row = requests.get_for_party(ctx, user, request_id)
    listing = listings_repo.get(ctx.conn, row["listing_id"])
    # İki varsayılan adresin orta noktası en adil yerdir. Adres yoksa ilanın konumu kullanılır.
    ends = [addresses_repo.default(ctx.conn, row[k]) or listing for k in ("giver_id", "receiver_id")]
    lat, lon = midpoint(ends[0]["latitude"], ends[0]["longitude"], ends[1]["latitude"], ends[1]["longitude"])
    ranked = sorted(((haversine_km(lat, lon, p["latitude"], p["longitude"]), p)
                     for p in repo.safe_points(ctx.conn, None, include_inactive=False)), key=lambda pair: pair[0])
    return [SafePointOut(**point, distance_km=round(distance, 2))
            for distance, point in ranked[:ctx.settings.safe_point_suggestions]]


def plan(ctx: Ctx, user: dict, request_id: int, data: MeetingIn) -> RequestOut:
    """Buluşma noktasını ve isteğe bağlı saati kaydeder. Geçmiş zaman kabul edilmez, karşı tarafa bildirim gider."""
    if data.meeting_at is not None and data.meeting_at <= utcnow():
        raise AppError("meeting.in_past", 422)
    with transaction(ctx.conn):
        row = requests.get_for_party(ctx, user, request_id)
        point = repo.safe_point(ctx.conn, data.safe_point_id)
        if point is None or not point["active"]:
            raise AppError("safe_point.not_found", 404)
        # Onaylı olmayan talepleri trg_meetings_insert_guard reddeder.
        repo.save(ctx.conn, request_id, point["id"], to_text(data.meeting_at) if data.meeting_at else None,
                  user["id"], now_text())
        notify(ctx, requests.other_party(row, user["id"]), "meeting.set", ("request", request_id),
               title=row["listing_title"])
        audit.record(ctx, user["id"], "meeting.set", request_id=request_id, safe_point_id=point["id"])
    return requests.out(ctx, user, request_id)


def report_no_show(ctx: Ctx, user: dict, request_id: int) -> RequestOut:
    """Karşı taraf gelmedi: talep iptal olur, stok ilana geri döner. Buluşma saatinden belli bir süre sonra bildirilebilir.

    Bekleme süresi, trafik veya gecikme yüzünden haksız yere “gelmedi” denmesini önler."""
    grace = ctx.settings.no_show_grace_minutes
    with transaction(ctx.conn):
        row = requests.get_for_party(ctx, user, request_id)
        meeting = repo.get(ctx.conn, request_id)
        if row["status"] != "APPROVED" or meeting is None or meeting["meeting_at"] is None:
            raise AppError("meeting.not_found", 409)
        if utcnow() < from_text(meeting["meeting_at"]) + timedelta(minutes=grace):
            raise AppError("meeting.too_early", 409, minutes=grace)
        absent = requests.other_party(row, user["id"])
        repo.mark_no_show(ctx.conn, request_id, absent, now_text())
        requests_repo.set_status(ctx.conn, request_id, "CANCELLED", status_reason="NO_SHOW", cancelled_by=user["id"])
        notify(ctx, absent, "meeting.no_show", ("request", request_id), title=row["listing_title"])
        audit.record(ctx, user["id"], "meeting.no_show", request_id=request_id, absent_user_id=absent)
    return requests.out(ctx, user, request_id)


# --- güvenli noktalar ---

def safe_points(ctx: Ctx, city: str | None, include_inactive: bool = False) -> list[dict]:
    """Güvenli noktalar listesi."""
    return repo.safe_points(ctx.conn, city, include_inactive)


def save_safe_point(ctx: Ctx, admin: dict, data: SafePointIn, point_id: int | None = None) -> dict:
    """Yönetici güvenli nokta ekler veya günceller (silmek yerine pasife alınır, geçmiş buluşmalar bozulmasın)."""
    with transaction(ctx.conn):
        if point_id is None:
            point_id = repo.create_safe_point(ctx.conn, **data.model_dump())
        elif repo.safe_point(ctx.conn, point_id) is None:
            raise AppError("safe_point.not_found", 404)
        else:
            repo.update_safe_point(ctx.conn, point_id, **data.model_dump())
        audit.record(ctx, admin["id"], "safe_point.saved", safe_point_id=point_id, active=data.active)
    return repo.safe_point(ctx.conn, point_id)
