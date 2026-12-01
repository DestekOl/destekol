"""Talep uç noktaları: talep, karar, iptal, teslim kodu, buluşma, mesajlaşma ve değerlendirme.

Katman: router. Bir bağışın baştan sona akışı buradadır: talep et -> sahibi kabul etsin -> güvenli nokta seç -> mesajlaş ->
teslim kodunu okut -> karşılıklı değerlendir.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter

from api.routers.deps import CtxDep, UserDep, VerifiedDep
from api.schemas.requests import (
    DecisionIn,
    HandoverIn,
    HandoverOut,
    MeetingIn,
    MessageIn,
    MessageOut,
    RequestIn,
    RequestOut,
    SafePointOut,
)
from api.schemas.trust import RatingIn, RequestRatingsOut
from api.services import handover, meetings, messages, requests, trust

# Yollar /api/v1 önekiyle main.py içinde bağlanır, her fonksiyonun kendi tags değeri vardır.
router = APIRouter()


@router.post("/listings/{listing_id}/requests", response_model=RequestOut, status_code=201, tags=["requests"])
def create(listing_id: int, data: RequestIn, ctx: CtxDep, user: VerifiedDep):
    """İlana talep gönderir. Kendi ilanına, stoktan fazla adede veya zaten açık talebi olduğu ilana talep gönderilemez."""
    return requests.create(ctx, user, listing_id, data)


@router.get("/listings/{listing_id}/my-request", response_model=RequestOut | None, tags=["requests"])
def my_request(listing_id: int, ctx: CtxDep, user: UserDep):
    """Kişinin bu ilana yaptığı son talep. Hiç talep yoksa null döner."""
    return requests.mine_for_listing(ctx, user, listing_id)


@router.get("/requests", response_model=list[RequestOut], tags=["requests"])
def my_requests(ctx: CtxDep, user: UserDep, direction: Literal["incoming", "outgoing", "all"] = "all",
                scope: Literal["active", "history", "all"] = "all", listing_id: int | None = None):
    """Taleplerim. incoming: ilanlarıma gelenler, outgoing: benim gönderdiklerim. scope: active (açık), history (kapanmış) veya all."""
    return requests.for_user(ctx, user, direction, scope, listing_id)


@router.get("/requests/{request_id}", response_model=RequestOut, tags=["requests"])
def detail(request_id: int, ctx: CtxDep, user: UserDep):
    """Talep ayrıntısı. Yalnız talebin iki tarafı görebilir, diğerleri 404 alır."""
    return requests.out(ctx, user, request_id)


@router.post("/requests/{request_id}/decision", response_model=RequestOut, tags=["requests"])
def decide(request_id: int, data: DecisionIn, ctx: CtxDep, user: UserDep):
    """İlan sahibi bekleyen talebi kabul (APPROVE) veya reddeder (REJECT). Kabulde stok ayrılır ve teslim kodu oluşur."""
    return requests.decide(ctx, user, request_id, data.decision == "APPROVE")


@router.post("/requests/{request_id}/cancel", response_model=RequestOut, tags=["requests"])
def cancel(request_id: int, ctx: CtxDep, user: UserDep):
    """Talebi iptal eder. Onaylı talepte stok ilana geri döner ve teslim kodu geçersiz olur."""
    return requests.cancel(ctx, user, request_id)


# --- teslim ---

@router.get("/requests/{request_id}/handover", response_model=HandoverOut, tags=["handover"])
def handover_code(request_id: int, ctx: CtxDep, user: UserDep):
    """Teslim kodu (QR ve PIN). Yalnız teslim alan kişi görebilir, veren göremez."""
    return handover.view(ctx, user, request_id)


@router.post("/handover", response_model=RequestOut, tags=["handover"])
def complete(data: HandoverIn, ctx: CtxDep, user: UserDep):
    """Veren, okuttuğu QR metnini veya PIN ile birlikte request_id gönderir. Doğruysa teslim tamamlanır, puan ve rozet işlenir."""
    return handover.complete(ctx, user, data.code, data.request_id)


# --- buluşma ---

@router.get("/safe-points", response_model=list[SafePointOut], tags=["meetings"])
def safe_points(ctx: CtxDep, city: str | None = None):
    """Aktif güvenli buluşma noktaları (isteğe bağlı şehre göre)."""
    return meetings.safe_points(ctx, city)


@router.get("/requests/{request_id}/safe-points", response_model=list[SafePointOut], tags=["meetings"])
def suggestions(request_id: int, ctx: CtxDep, user: UserDep):
    """İki tarafın adresleri arasındaki orta noktaya en yakın güvenli noktalar."""
    return meetings.suggest(ctx, user, request_id)


@router.post("/requests/{request_id}/meeting", response_model=RequestOut, tags=["meetings"])
def plan_meeting(request_id: int, data: MeetingIn, ctx: CtxDep, user: UserDep):
    """Buluşma noktasını ve isteğe bağlı saati belirler. Yalnız onaylı talepte yapılabilir."""
    return meetings.plan(ctx, user, request_id, data)


@router.post("/requests/{request_id}/no-show", response_model=RequestOut, tags=["meetings"])
def no_show(request_id: int, ctx: CtxDep, user: UserDep):
    """Karşı taraf buluşmaya gelmedi bildirimi. Buluşma saatinden sonra belirli süre geçmişse talep iptal olur ve stok geri döner."""
    return meetings.report_no_show(ctx, user, request_id)


# --- mesajlar ---

@router.get("/requests/{request_id}/messages", response_model=list[MessageOut], tags=["messages"])
def conversation(request_id: int, ctx: CtxDep, user: UserDep):
    """Yazışmayı açar. Okumak, karşı tarafın mesajlarını okundu yapar."""
    return messages.conversation(ctx, user, request_id)


@router.post("/requests/{request_id}/messages", response_model=MessageOut, status_code=201, tags=["messages"])
def send_message(request_id: int, data: MessageIn, ctx: CtxDep, user: UserDep):
    """Mesaj gönderir. Reddedilmiş veya iptal edilmiş talepte yazışma kapalıdır (409)."""
    return messages.send(ctx, user, request_id, data.body)


# --- değerlendirme ---

@router.get("/requests/{request_id}/ratings", response_model=RequestRatingsOut, tags=["trust"])
def ratings(request_id: int, ctx: CtxDep, user: UserDep):
    """Talepteki değerlendirme durumu. Karşı tarafın yorumu, siz de puanlayana kadar görünmez."""
    return trust.request_ratings(ctx, user, request_id)


@router.post("/requests/{request_id}/ratings", response_model=RequestRatingsOut, status_code=201, tags=["trust"])
def rate(request_id: int, data: RatingIn, ctx: CtxDep, user: UserDep):
    """Teslimden sonra karşı tarafı 1-5 puanla değerlendirir (talep başına bir kez)."""
    return trust.rate(ctx, user, request_id, data)
