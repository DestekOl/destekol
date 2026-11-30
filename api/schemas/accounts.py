from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from api.config.settings import Settings
from api.core.phone import mask_phone
from api.core.text import display_name
from api.schemas.common import (
    AccountStatus,
    AccountType,
    City,
    IdentityStatus,
    Latitude,
    Longitude,
    Password,
    PersonName,
)


def is_verified(user: dict, channel: str) -> bool:
    if channel == "identity":
        return user["identity_status"] == "APPROVED"
    return user[f"{channel}_verified_at"] is not None


def missing_verifications(user: dict, settings: Settings) -> list[str]:
    return [c for c in settings.required_verifications if not is_verified(user, c)]


class RegisterIn(BaseModel):
    account_type: AccountType = "INDIVIDUAL"
    organization_name: str | None = Field(default=None, min_length=2, max_length=120)
    first_name: PersonName
    last_name: PersonName
    email: EmailStr
    phone: str = Field(min_length=10, max_length=20)
    password: Password
    kvkk_consent: bool


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdate(BaseModel):
    first_name: PersonName | None = None
    last_name: PersonName | None = None
    phone: str | None = Field(default=None, min_length=10, max_length=20)
    email: EmailStr | None = None
    # Only needed when the e-mail changes: it is the key to password reset.
    current_password: str | None = Field(default=None, max_length=128)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: Password


class PasswordForgot(BaseModel):
    email: EmailStr


class PasswordReset(BaseModel):
    email: EmailStr
    code: str = Field(min_length=4, max_length=10)
    new_password: Password


class AccountDelete(BaseModel):
    password: str = Field(min_length=1, max_length=128)


class VerificationState(BaseModel):
    email: bool
    phone: bool
    edu: bool
    identity: IdentityStatus
    missing: list[str]


class MeOut(BaseModel):
    id: int
    account_type: AccountType
    organization_name: str | None
    first_name: str
    last_name: str
    display_name: str
    email: str
    phone_masked: str | None
    role: Literal["USER", "ADMIN"]
    status: AccountStatus
    edu_email: str | None
    tc_masked: str | None
    identity_note: str | None
    points: int
    given_count: int
    received_count: int
    verification: VerificationState
    can_transact: bool
    created_at: datetime

    @classmethod
    def build(cls, user: dict, settings: Settings) -> "MeOut":
        missing = missing_verifications(user, settings)
        return cls(
            **{k: user[k] for k in ("id", "account_type", "organization_name", "first_name", "last_name", "email",
                                    "role", "status", "edu_email", "tc_masked", "identity_note", "points",
                                    "given_count", "received_count", "created_at")},
            display_name=display_name(user),
            phone_masked=mask_phone(user["phone"]) if user["phone"] else None,
            verification=VerificationState(
                email=is_verified(user, "email"), phone=is_verified(user, "phone"), edu=is_verified(user, "edu"),
                identity=user["identity_status"], missing=missing),
            can_transact=not missing and user["status"] == "ACTIVE",
        )


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: MeOut


class CodeSendIn(BaseModel):
    # Only for the .edu channel: the student e-mail is separate from the login e-mail.
    email: EmailStr | None = None


class CodeSendOut(BaseModel):
    sent_to: str
    expires_at: datetime
    # Filled only when APP_ENV=local, so testers need no inbox.
    dev_code: str | None = None


class ForgotOut(BaseModel):
    dev_code: str | None = None


class CodeConfirmIn(BaseModel):
    code: str = Field(min_length=4, max_length=10)


class IdentityIn(BaseModel):
    tckn: str = Field(min_length=11, max_length=11)
    first_name: PersonName
    last_name: PersonName
    birth_year: int = Field(ge=1900, le=2100)


class AddressIn(BaseModel):
    title: str = Field(min_length=2, max_length=40)
    city: City
    district: str = Field(min_length=2, max_length=60)
    neighborhood: str | None = Field(default=None, max_length=80)
    line: str | None = Field(default=None, max_length=200)
    latitude: Latitude
    longitude: Longitude
    is_default: bool = False


class AddressOut(AddressIn):
    id: int


class PublicUserOut(BaseModel):
    id: int
    account_type: AccountType
    display_name: str
    email_verified: bool
    phone_verified: bool
    edu_verified: bool
    identity_verified: bool
    points: int
    member_since: datetime

    @classmethod
    def build(cls, user: dict) -> "PublicUserOut":
        return cls(id=user["id"], account_type=user["account_type"], display_name=display_name(user),
                   email_verified=is_verified(user, "email"), phone_verified=is_verified(user, "phone"),
                   edu_verified=is_verified(user, "edu"), identity_verified=is_verified(user, "identity"),
                   points=user["points"], member_since=user["created_at"])


# --- admin ---

class AdminUserOut(BaseModel):
    id: int
    account_type: AccountType
    organization_name: str | None
    first_name: str
    last_name: str
    email: str
    phone: str | None
    role: Literal["USER", "ADMIN"]
    status: AccountStatus
    status_reason: str | None
    email_verified_at: datetime | None
    phone_verified_at: datetime | None
    edu_email: str | None
    edu_verified_at: datetime | None
    identity_status: IdentityStatus
    identity_name: str | None
    tc_masked: str | None
    birth_year: int | None
    identity_submitted_at: datetime | None
    points: int
    given_count: int
    received_count: int
    created_at: datetime


class IdentityReviewIn(BaseModel):
    decision: Literal["APPROVE", "REJECT"]
    note: str | None = Field(default=None, max_length=300)


class StatusChangeIn(BaseModel):
    status: Literal["ACTIVE", "SUSPENDED"]
    reason: str | None = Field(default=None, max_length=300)
