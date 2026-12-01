"""Talep, teslim kodu, buluşma, mesaj ve güvenli nokta şemaları.

Katman: şema (Pydantic). RequestOut.build, aynı talebi bakan kişiye göre gösterir: my_role ile kişinin veren mi
alan mı olduğunu söyler. Veren ve alan ilanın türünden türetilir (db/migrations/0006_views.sql, v_requests).
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from api.core.text import display_name
from api.schemas.common import City, Kind, Latitude, ListingStatus, Longitude, Moment, RequestStatus
from api.schemas.listings import photo_url


class RequestIn(BaseModel):
    """Talep gövdesi: kaç adet istendiği ve isteğe bağlı kısa not."""

    quantity: int = Field(default=1, ge=1, le=100)
    note: str = Field(default="", max_length=500)


class DecisionIn(BaseModel):
    """İlan sahibinin talebe kararı: kabul veya ret."""

    decision: Literal["APPROVE", "REJECT"]


class HandoverIn(BaseModel):
    """Teslim kodunu girme isteği: QR içeriği veya 6 haneli PIN."""

    code: str = Field(min_length=4, max_length=200)
    # PIN ile birlikte zorunludur (PIN tek başına hangi talep olduğunu söylemez). QR kendi başına talebi belirler.
    request_id: int | None = None


class HandoverOut(BaseModel):
    """Alıcıya gösterilen teslim kodu: QR içeriği, elle girilecek PIN ve çizilmiş QR (SVG)."""

    payload: str
    pin: str
    qr_svg: str


class MeetingIn(BaseModel):
    """Buluşma planı: seçilen güvenli nokta ve isteğe bağlı saat (saat dilimi şart)."""

    safe_point_id: int
    meeting_at: Moment | None = None


class MessageIn(BaseModel):
    """Mesaj gövdesi. En az bir boşluk dışı karakter içermeli, yalnız boşluktan oluşan mesaj reddedilir."""

    body: str = Field(min_length=1, max_length=1000, pattern=r"\S")


class MessageOut(BaseModel):
    """Mesaj cevabı. mine: bakan kişi gönderen mi, read: karşı taraf okudu mu."""

    id: int
    body: str
    mine: bool
    read: bool
    created_at: datetime

    @classmethod
    def build(cls, row: dict, viewer_id: int) -> "MessageOut":
        """Satırı bakana göre kurar: gönderen kimliği yerine yalnız mine bilgisi verilir."""
        return cls(id=row["id"], body=row["body"], mine=row["sender_id"] == viewer_id,
                   read=row["read_at"] is not None, created_at=row["created_at"])


class SafePointIn(BaseModel):
    """Güvenli buluşma noktası oluşturma gövdesi (yönetici). Karakol, belediye, kampüs gibi kalabalık ve kameralı yerler."""

    name: str = Field(min_length=3, max_length=120)
    type: Literal["POLICE", "MUNICIPALITY", "CAMPUS", "MALL", "PTT", "OTHER"]
    city: City
    district: str = Field(min_length=2, max_length=60)
    address: str = Field(min_length=3, max_length=200)
    latitude: Latitude
    longitude: Longitude
    active: bool = True


class SafePointOut(SafePointIn):
    """Güvenli nokta cevabı. distance_km yalnız öneri listesinde (iki tarafa yakınlık) dolar."""

    id: int
    distance_km: float | None = None


class PartyOut(BaseModel):
    """Talebin bir tarafı (veren veya alan): herkese açık ad ve kimlik doğrulama durumu."""

    id: int
    display_name: str
    identity_verified: bool


class RequestListingOut(BaseModel):
    """Talebin bağlı olduğu ilanın kısa özeti."""

    id: int
    title: str
    kind: Kind
    category: str
    status: ListingStatus
    photo_url: str | None
    city: str
    district: str


class MeetingOut(BaseModel):
    """Buluşma cevabı. set_by_me: planı bakan kişi mi yaptı. absent_user_id yalnız NO_SHOW durumunda doludur."""

    status: Literal["SCHEDULED", "COMPLETED", "CANCELLED", "NO_SHOW"]
    meeting_at: datetime | None
    set_by_me: bool
    absent_user_id: int | None
    safe_point: SafePointOut


class RequestOut(BaseModel):
    """Talep cevabı: ilan özeti, taraflar, buluşma, okunmamış mesaj sayısı ve bakanın rolü."""

    id: int
    status: RequestStatus
    status_reason: str | None
    quantity: int
    note: str
    listing: RequestListingOut
    giver: PartyOut
    receiver: PartyOut
    # Bakan kişi bu talepte veren mi alan mı? Bağış ilanında sahip verendir, ihtiyaç ilanında sahip alandır.
    my_role: Literal["GIVER", "RECEIVER"]
    # Talebe yanıt (kabul veya ret) verebilen kişi ilanın sahibidir, rolü ne olursa olsun.
    is_listing_owner: bool
    meeting: MeetingOut | None
    unread_messages: int
    created_at: datetime
    decided_at: datetime | None
    delivered_at: datetime | None

    @classmethod
    def build(cls, row: dict, viewer_id: int, unread: int, safe_point: dict | None) -> "RequestOut":
        """v_requests görünümünden gelen satırdan cevabı kurar. Buluşma planı yoksa meeting None olur."""
        return cls(
            **{k: row[k] for k in ("id", "status", "status_reason", "quantity", "note", "created_at", "decided_at",
                                   "delivered_at")},
            listing=RequestListingOut(
                id=row["listing_id"], title=row["listing_title"], kind=row["listing_kind"],
                category=row["category_code"], status=row["listing_status"], photo_url=photo_url(row["photo_path"]),
                city=row["city"], district=row["district"]),
            giver=_party(row, "giver"), receiver=_party(row, "receiver"),
            my_role="GIVER" if viewer_id == row["giver_id"] else "RECEIVER",
            is_listing_owner=viewer_id == row["owner_id"],
            meeting=MeetingOut(status=row["meeting_status"], meeting_at=row["meeting_at"],
                               set_by_me=row["meeting_set_by"] == viewer_id, absent_user_id=row["absent_user_id"],
                               safe_point=SafePointOut(**safe_point)) if safe_point else None,
            unread_messages=unread,
        )


def _party(row: dict, prefix: str) -> PartyOut:
    """Satırdaki giver_* veya receiver_* sütunlarını tek bir taraf nesnesine toplar."""
    user = {k: row[f"{prefix}_{k}"] for k in ("first_name", "last_name", "organization_name")}
    return PartyOut(id=row[f"{prefix}_id"], display_name=display_name(user),
                    identity_verified=row[f"{prefix}_identity_status"] == "APPROVED")
