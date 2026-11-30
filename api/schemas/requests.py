from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from api.core.text import display_name
from api.schemas.common import City, Kind, Latitude, ListingStatus, Longitude, Moment, RequestStatus
from api.schemas.listings import photo_url


class RequestIn(BaseModel):
    quantity: int = Field(default=1, ge=1, le=100)
    note: str = Field(default="", max_length=500)


class DecisionIn(BaseModel):
    decision: Literal["APPROVE", "REJECT"]


class HandoverIn(BaseModel):
    code: str = Field(min_length=4, max_length=200)
    # Required with a PIN; a scanned QR identifies the request by itself.
    request_id: int | None = None


class HandoverOut(BaseModel):
    payload: str
    pin: str
    qr_svg: str


class MeetingIn(BaseModel):
    safe_point_id: int
    meeting_at: Moment | None = None


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=1000, pattern=r"\S")


class MessageOut(BaseModel):
    id: int
    body: str
    mine: bool
    read: bool
    created_at: datetime

    @classmethod
    def build(cls, row: dict, viewer_id: int) -> "MessageOut":
        return cls(id=row["id"], body=row["body"], mine=row["sender_id"] == viewer_id,
                   read=row["read_at"] is not None, created_at=row["created_at"])


class SafePointIn(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    type: Literal["POLICE", "MUNICIPALITY", "CAMPUS", "MALL", "PTT", "OTHER"]
    city: City
    district: str = Field(min_length=2, max_length=60)
    address: str = Field(min_length=3, max_length=200)
    latitude: Latitude
    longitude: Longitude
    active: bool = True


class SafePointOut(SafePointIn):
    id: int
    distance_km: float | None = None


class PartyOut(BaseModel):
    id: int
    display_name: str
    identity_verified: bool


class RequestListingOut(BaseModel):
    id: int
    title: str
    kind: Kind
    category: str
    status: ListingStatus
    photo_url: str | None
    city: str
    district: str


class MeetingOut(BaseModel):
    status: Literal["SCHEDULED", "COMPLETED", "CANCELLED", "NO_SHOW"]
    meeting_at: datetime | None
    set_by_me: bool
    absent_user_id: int | None
    safe_point: SafePointOut


class RequestOut(BaseModel):
    id: int
    status: RequestStatus
    status_reason: str | None
    quantity: int
    note: str
    listing: RequestListingOut
    giver: PartyOut
    receiver: PartyOut
    my_role: Literal["GIVER", "RECEIVER"]
    is_listing_owner: bool
    meeting: MeetingOut | None
    unread_messages: int
    created_at: datetime
    decided_at: datetime | None
    delivered_at: datetime | None

    @classmethod
    def build(cls, row: dict, viewer_id: int, unread: int, safe_point: dict | None) -> "RequestOut":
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
    user = {k: row[f"{prefix}_{k}"] for k in ("first_name", "last_name", "organization_name")}
    return PartyOut(id=row[f"{prefix}_id"], display_name=display_name(user),
                    identity_verified=row[f"{prefix}_identity_status"] == "APPROVED")
