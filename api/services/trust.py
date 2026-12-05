"""Güven servisi: herkese açık profil, karşılıklı değerlendirme ve şikayetler.

Katman: servis. Değerlendirme yalnız teslim edilmiş talepte ve yalnız taraflar arasında yapılır (trigger ister). Karşı tarafın
yorumu, siz de değerlendirene kadar görünmez (misilleme puanı önlemek için).
"""
from __future__ import annotations

from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.repositories import trust as repo
from api.repositories import users as users_repo
from api.schemas.accounts import PublicUserOut
from api.schemas.trust import ProfileOut, RatingIn, RatingOut, ReportIn, RequestRatingsOut
from api.services import audit, badges, identity, listings, requests
from api.services.notifications import notify


def profile(ctx: Ctx, user_id: int, viewer: dict | None) -> ProfileOut:
    """Herkese açık profil. Yönetici profilleri başkalarına gösterilmez (404), ama hesabın sahibi kendisininkini görebilir."""
    user = identity.get_user(ctx, user_id)
    if user["role"] == "ADMIN" and (viewer is None or viewer["id"] != user_id):
        raise AppError("user.not_found", 404)
    return ProfileOut(
        user=PublicUserOut.build(user), rating=users_repo.rating_summary(ctx.conn, user_id),
        given=user["given_count"], received=user["received_count"], badges=repo.badges(ctx.conn, user_id),
        recent_ratings=[RatingOut.build(r) for r in repo.revealed_ratings(ctx.conn, user_id)])


def request_ratings(ctx: Ctx, user: dict, request_id: int) -> RequestRatingsOut:
    """Talepteki değerlendirme durumu: benimki, (ben de puanladıysam) karşı tarafınki ve hâlâ puanlayabilir miyim."""
    row = requests.get_for_party(ctx, user, request_id)
    ratings = repo.ratings_of_request(ctx.conn, request_id)
    mine = ratings.get(user["id"])
    # Karşı tarafın değerlendirmesi, siz de puanlayana kadar açılmaz: kimse diğerinin puanına bakıp misilleme yapmasın.
    theirs = ratings.get(requests.other_party(row, user["id"])) if mine else None
    return RequestRatingsOut(can_rate=row["status"] == "DELIVERED" and mine is None,
                             mine=RatingOut.build(mine), theirs=RatingOut.build(theirs))


def rate(ctx: Ctx, user: dict, request_id: int, data: RatingIn) -> RequestRatingsOut:
    """Karşı tarafı puanlar. Puanlanan kişinin rozetleri (ör. Güvenilir) yeniden hesaplanır."""
    with transaction(ctx.conn):
        row = requests.get_for_party(ctx, user, request_id)
        ratee = requests.other_party(row, user["id"])
        # Teslim edilmemiş talebi trg_ratings_insert_guard, ikinci puanı UNIQUE (request_id, rater_id) kısıtı reddeder.
        repo.add_rating(ctx.conn, request_id=request_id, rater_id=user["id"], ratee_id=ratee, score=data.score,
                        comment=data.comment.strip())
        badges.evaluate(ctx, ratee)
        audit.record(ctx, user["id"], "rating.created", request_id=request_id, ratee_id=ratee, score=data.score)
    return request_ratings(ctx, user, request_id)


def report(ctx: Ctx, user: dict, data: ReportIn) -> int:
    """Şikayet oluşturur. Kişi kendini şikayet edemez. Şikayet edilen kişi, ilan şikayetinde ilanın sahibidir."""
    if data.target_type == "LISTING":
        subject_id = listings.get(ctx, data.target_id)["owner_id"]
    else:
        subject_id = identity.get_user(ctx, data.target_id)["id"]
    if subject_id == user["id"]:
        raise AppError("report.self", 409)
    with transaction(ctx.conn):
        report_id = repo.add_report(ctx.conn, reporter_id=user["id"], target_type=data.target_type,
                                    target_id=data.target_id, subject_user_id=subject_id, reason=data.reason,
                                    details=data.details.strip())
        audit.record(ctx, user["id"], "report.created", report_id=report_id, subject_user_id=subject_id)
    return report_id


def reports(ctx: Ctx, status: str | None) -> list[dict]:
    """Yönetici şikayet kuyruğu. Çok kişi tarafından şikayet edilenler üstte gelir."""
    return repo.reports(ctx.conn, status, None, ctx.settings.report_flag_threshold)


def resolve(ctx: Ctx, admin: dict, report_id: int, status: str, note: str) -> dict:
    """Yönetici şikayeti çözer veya reddeder. Şikayet eden kişiye bildirim gider."""
    with transaction(ctx.conn):
        row = repo.report(ctx.conn, report_id)
        if row is None:
            raise AppError("report.not_found", 404)
        if row["status"] != "OPEN":
            raise AppError("report.closed", 409)
        repo.close_report(ctx.conn, report_id, status=status, resolution=note, resolved_by=admin["id"],
                          resolved_at=now_text())
        notify(ctx, row["reporter_id"], "report.resolved")
        audit.record(ctx, admin["id"], "report.resolved", report_id=report_id, status=status)
    return repo.reports(ctx.conn, None, report_id, ctx.settings.report_flag_threshold)[0]
