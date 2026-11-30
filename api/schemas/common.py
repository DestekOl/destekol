from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, Field

from api.config.catalog import PROVINCES
from api.core.text import squeeze


def _known_city(value: str) -> str:
    if value not in PROVINCES:
        raise ValueError("unknown province")
    return value


City = Annotated[str, AfterValidator(_known_city)]
Latitude = Annotated[float, Field(ge=-90, le=90)]
Longitude = Annotated[float, Field(ge=-180, le=180)]
# A time without an offset is ambiguous, so it is rejected instead of guessed.
Moment = AwareDatetime
PersonName = Annotated[str, AfterValidator(squeeze), Field(min_length=2, max_length=60)]
Password = Annotated[str, Field(min_length=8, max_length=128)]

Kind = Literal["OFFER", "NEED"]
Condition = Literal["NEW", "LIKE_NEW", "GOOD", "USED"]
ListingStatus = Literal["ACTIVE", "EXHAUSTED", "COMPLETED", "CLOSED", "EXPIRED", "REMOVED"]
ReviewStatus = Literal["PENDING", "APPROVED", "REJECTED"]
RequestStatus = Literal["PENDING", "APPROVED", "REJECTED", "CANCELLED", "DELIVERED"]
IdentityStatus = Literal["NONE", "PENDING", "APPROVED", "REJECTED"]
AccountStatus = Literal["ACTIVE", "SUSPENDED", "DELETED"]
AccountType = Literal["INDIVIDUAL", "ORGANIZATION"]
Channel = Literal["email", "phone", "edu"]
