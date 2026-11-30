from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from api.core.text import display_name
from api.schemas.accounts import PublicUserOut


class RatingIn(BaseModel):
    score: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=400)


class RatingOut(BaseModel):
    id: int
    score: int
    comment: str
    rater_name: str
    created_at: datetime

    @classmethod
    def build(cls, row: dict | None) -> "RatingOut | None":
        if row is None:
            return None
        return cls(id=row["id"], score=row["score"], comment=row["comment"], rater_name=display_name(row),
                   created_at=row["created_at"])


class RequestRatingsOut(BaseModel):
    can_rate: bool
    mine: RatingOut | None
    theirs: RatingOut | None


class BadgeOut(BaseModel):
    code: str
    awarded_at: datetime


class RatingSummary(BaseModel):
    average: float | None
    count: int


class ProfileOut(BaseModel):
    user: PublicUserOut
    rating: RatingSummary
    given: int
    received: int
    badges: list[BadgeOut]
    recent_ratings: list[RatingOut]


class ReportIn(BaseModel):
    target_type: Literal["LISTING", "USER"]
    target_id: int
    reason: Literal["FRAUD", "INAPPROPRIATE", "NO_SHOW", "SPAM", "OTHER"]
    details: str = Field(default="", max_length=1000)


class ReportCreated(BaseModel):
    id: int


class ReportOut(BaseModel):
    id: int
    target_type: Literal["LISTING", "USER"]
    target_id: int
    target_label: str
    subject_user_id: int
    subject_name: str
    subject_open_reports: int
    reporter_name: str
    reason: str
    details: str
    status: Literal["OPEN", "RESOLVED", "DISMISSED"]
    resolution: str | None
    created_at: datetime
    resolved_at: datetime | None


class ReportResolveIn(BaseModel):
    status: Literal["RESOLVED", "DISMISSED"]
    note: str = Field(min_length=2, max_length=300)


class NotificationOut(BaseModel):
    id: int
    kind: str
    title: str
    body: str
    target_type: str | None
    target_id: int | None
    read_at: datetime | None
    created_at: datetime


class UnreadOut(BaseModel):
    count: int


class AuditOut(BaseModel):
    id: int
    action: str
    actor_id: int | None
    actor_name: str | None
    detail: dict[str, Any]
    ip_address: str | None
    created_at: datetime
