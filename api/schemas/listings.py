from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from api.core.text import display_name, fold, squeeze
from api.schemas.common import Condition, Kind, ListingStatus, Moment, ReviewStatus

# Tags are stored folded, so "Siyah" and "siyah" are the same tag.
TagText = Annotated[str, AfterValidator(lambda v: fold(squeeze(v))), Field(min_length=1)]


class CategoryIn(BaseModel):
    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]{1,23}$")
    name: str = Field(min_length=2, max_length=60)
    description: str = Field(default="", max_length=200)
    icon: str = Field(default="box", max_length=40)
    perishable: bool = False
    active: bool = True
    sort_order: int = Field(default=100, ge=0, le=1000)


class CategoryOut(CategoryIn):
    id: int


class Tag(BaseModel):
    key: TagText = Field(max_length=30, pattern=r"^[^:]*[^:\s][^:]*$")
    value: TagText = Field(max_length=60, pattern=r"\S")


class TagUse(BaseModel):
    key: str
    value: str
    uses: int


class ListingIn(BaseModel):
    kind: Kind
    category: str
    title: str = Field(min_length=3, max_length=120, pattern=r"\S.*\S")
    description: str = Field(default="", max_length=2000)
    condition: Condition | None = None
    quantity: int = Field(default=1, ge=1, le=100)
    tags: list[Tag] = []
    address_id: int
    hygiene_confirmed: bool = False
    # Optional earlier expiry (e.g. food that must be eaten today); capped by the category lifetime.
    expires_at: Moment | None = None


class ListingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=120, pattern=r"\S.*\S")
    description: str | None = Field(default=None, max_length=2000)
    condition: Condition | None = None
    quantity: int | None = Field(default=None, ge=1, le=100)
    tags: list[Tag] | None = None


class OwnerOut(BaseModel):
    id: int
    account_type: str
    display_name: str
    identity_verified: bool
    edu_verified: bool
    points: int


class ListingOut(BaseModel):
    id: int
    kind: Kind
    category: str
    category_name: str
    title: str
    description: str
    condition: Condition | None
    total_quantity: int
    remaining_quantity: int
    tags: list[Tag]
    hygiene_confirmed: bool
    city: str
    district: str
    # Rounded for everyone except the owner and admins; see settings.public_coord_decimals.
    latitude: float
    longitude: float
    approximate: bool
    distance_km: float | None
    photo_url: str | None
    review_status: ReviewStatus
    review_note: str | None
    status: ListingStatus
    status_reason: str | None
    expires_at: datetime
    created_at: datetime
    owner: OwnerOut
    is_mine: bool

    @classmethod
    def build(cls, row: dict, tags: list[dict], *, viewer: dict | None, decimals: int,
              distance_km: float | None = None) -> "ListingOut":
        mine = viewer is not None and viewer["id"] == row["owner_id"]
        exact = mine or (viewer is not None and viewer["role"] == "ADMIN")
        lat, lon = row["latitude"], row["longitude"]
        if not exact:
            lat, lon = round(lat, decimals), round(lon, decimals)
        owner = {k.removeprefix("owner_"): v for k, v in row.items() if k.startswith("owner_")}
        copied = ("id", "kind", "category_name", "title", "description", "condition", "total_quantity",
                  "remaining_quantity", "hygiene_confirmed", "city", "district", "review_status", "review_note",
                  "status", "status_reason", "expires_at", "created_at")
        return cls(
            **{k: row[k] for k in copied}, category=row["category_code"], tags=tags, latitude=lat, longitude=lon,
            approximate=not exact, distance_km=round(distance_km, 2) if distance_km is not None else None,
            photo_url=photo_url(row["photo_path"]), is_mine=mine,
            owner=OwnerOut(id=owner["id"], account_type=owner["account_type"], display_name=display_name(owner),
                           identity_verified=owner["identity_status"] == "APPROVED",
                           edu_verified=owner["edu_verified_at"] is not None, points=owner["points"]),
        )


def photo_url(path: str | None) -> str | None:
    return f"/uploads/{path}" if path else None


class ListingPage(BaseModel):
    items: list[ListingOut]
    total: int


class ReviewIn(BaseModel):
    decision: Literal["APPROVE", "REJECT"]
    note: str | None = Field(default=None, max_length=300)


class RemoveIn(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


class QuotaOut(BaseModel):
    used: int
    limit: int
    remaining: int
    window_days: int
    next_slot_at: datetime | None
