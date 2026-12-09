"""Hesap, doğrulama, kimlik, adres ve yönetici kullanıcı şemaları (istek ve cevap gövdeleri).

Katman: şema (Pydantic). *In ile biten sınıflar istemciden gelen veriyi, *Out ile biten sınıflar istemciye
giden veriyi tanımlar. Parola özeti, tam T.C. numarası gibi gizli alanlar hiçbir Out sınıfında yer almaz.
"""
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
from api.schemas.listings import photo_url


def is_verified(user: dict, channel: str) -> bool:
    """Kanalın (email, phone, edu veya identity) doğrulanıp doğrulanmadığı. Kimlik için onaylanmış olmak gerekir."""
    if channel == "identity":
        return user["identity_status"] == "APPROVED"
    return user[f"{channel}_verified_at"] is not None


def missing_verifications(user: dict, settings: Settings) -> list[str]:
    """Ayarlarda zorunlu olup kullanıcının henüz tamamlamadığı doğrulamalar (boşsa işlem yapabilir)."""
    return [c for c in settings.required_verifications if not is_verified(user, c)]


class RegisterIn(BaseModel):
    """Kayıt isteği. kvkk_consent true değilse servis kaydı reddeder."""

    account_type: AccountType = "INDIVIDUAL"
    organization_name: str | None = Field(default=None, min_length=2, max_length=120)
    first_name: PersonName
    last_name: PersonName
    email: EmailStr
    # Telefon serbest yazılır (0555 123 45 67 gibi), servis +905... biçimine çevirir.
    phone: str = Field(min_length=10, max_length=20)
    password: Password
    # KVKK aydınlatma metninin kabulü. Yasal gereklilik, kabul anı users.kvkk_accepted_at alanına yazılır.
    kvkk_consent: bool


class LoginIn(BaseModel):
    """Giriş isteği. Parola için yalnız üst sınır vardır: eski veya kısa parolalı hesap da girebilsin."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdate(BaseModel):
    """Profil güncelleme. Gönderilmeyen (None) alan değişmez."""

    first_name: PersonName | None = None
    last_name: PersonName | None = None
    phone: str | None = Field(default=None, min_length=10, max_length=20)
    email: EmailStr | None = None
    # Yalnız e-posta değişirken gerekir: e-posta parola sıfırlamanın anahtarı olduğu için mevcut parola istenir.
    current_password: str | None = Field(default=None, max_length=128)


class PasswordChange(BaseModel):
    """Oturum açıkken parola değiştirme isteği (mevcut parola şart)."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: Password


class PasswordForgot(BaseModel):
    """Parolamı unuttum isteği: koda ilişkin e-posta gönderilir."""

    email: EmailStr


class PasswordReset(BaseModel):
    """E-postadaki kodla yeni parola belirleme isteği."""

    email: EmailStr
    code: str = Field(min_length=4, max_length=10)
    new_password: Password


class AccountDelete(BaseModel):
    """Hesap kapatma isteği. Yanlışlıkla veya çalınmış oturumla silinmesin diye parola istenir."""

    password: str = Field(min_length=1, max_length=128)


class VerificationState(BaseModel):
    """Hesabın doğrulama durumu özeti. missing: işlem yapabilmek için eksik kalan doğrulamalar."""

    email: bool
    phone: bool
    edu: bool
    identity: IdentityStatus
    missing: list[str]


class MeOut(BaseModel):
    """Giriş yapan kişinin kendi hesabı. Telefon maskelidir, parola özeti hiç yer almaz."""

    id: int
    account_type: AccountType
    organization_name: str | None
    first_name: str
    last_name: str
    display_name: str
    # Profil resminin /uploads/... adresi; yoksa None (istemci baş harfleri gösterir).
    avatar_url: str | None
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
    # Eksik doğrulama yoksa ve hesap aktifse ilan açabilir ve talep gönderebilir.
    can_transact: bool
    created_at: datetime

    @classmethod
    def build(cls, user: dict, settings: Settings) -> "MeOut":
        """Veritabanı satırından cevabı kurar: ortak alanlar kopyalanır, ad ve telefon maskelenir."""
        missing = missing_verifications(user, settings)
        return cls(
            **{k: user[k] for k in ("id", "account_type", "organization_name", "first_name", "last_name", "email",
                                    "role", "status", "edu_email", "tc_masked", "identity_note", "points",
                                    "given_count", "received_count", "created_at")},
            display_name=display_name(user), avatar_url=photo_url(user["avatar_path"]),
            phone_masked=mask_phone(user["phone"]) if user["phone"] else None,
            verification=VerificationState(
                email=is_verified(user, "email"), phone=is_verified(user, "phone"), edu=is_verified(user, "edu"),
                identity=user["identity_status"], missing=missing),
            can_transact=not missing and user["status"] == "ACTIVE",
        )


class TokenOut(BaseModel):
    """Giriş cevabı: oturum anahtarı ve kullanıcı bilgisi. İstemci anahtarı Authorization: Bearer ile geri yollar."""

    access_token: str
    token_type: str = "bearer"
    user: MeOut


class CodeSendIn(BaseModel):
    """Doğrulama kodu isteği."""

    # Yalnız .edu kanalı için: öğrenci e-postası giriş e-postasından ayrıdır.
    email: EmailStr | None = None


class CodeSendOut(BaseModel):
    """Kodun nereye gönderildiği ve ne zamana kadar geçerli olduğu."""

    sent_to: str
    expires_at: datetime
    # Yalnız APP_ENV=local iken dolar: test eden kişi gelen kutusuna bakmak zorunda kalmasın.
    dev_code: str | None = None


class ForgotOut(BaseModel):
    """Parolamı unuttum cevabı. E-posta kayıtlı olsun olmasın aynı cevap döner: hesap varlığı sızdırılmaz."""

    dev_code: str | None = None


class CodeConfirmIn(BaseModel):
    """Kodu onaylama isteği."""

    code: str = Field(min_length=4, max_length=10)


class IdentityIn(BaseModel):
    """Kimlik başvurusu. T.C. numarası yalnız doğrulama ve özet için kullanılır, düz haliyle saklanmaz."""

    tckn: str = Field(min_length=11, max_length=11)
    first_name: PersonName
    last_name: PersonName
    birth_year: int = Field(ge=1900, le=2100)


class AddressIn(BaseModel):
    """Adres oluşturma ve güncelleme gövdesi. Koordinatlar harita seçiminden gelir."""

    title: str = Field(min_length=2, max_length=40)
    city: City
    district: str = Field(min_length=2, max_length=60)
    neighborhood: str | None = Field(default=None, max_length=80)
    line: str | None = Field(default=None, max_length=200)
    latitude: Latitude
    longitude: Longitude
    is_default: bool = False


class AddressOut(AddressIn):
    """Adres cevabı: AddressIn alanları artı id."""

    id: int


class PublicUserOut(BaseModel):
    """Başkalarına gösterilen herkese açık profil bilgisi. E-posta, telefon ve gerçek ad yer almaz."""

    id: int
    account_type: AccountType
    display_name: str
    avatar_url: str | None
    email_verified: bool
    phone_verified: bool
    edu_verified: bool
    identity_verified: bool
    # Yönetici rozeti ("Yönetici") için.
    is_admin: bool
    points: int
    member_since: datetime

    @classmethod
    def build(cls, user: dict) -> "PublicUserOut":
        """Veritabanı satırından herkese açık görünümü kurar (yalnız doğrulama durumları açılır, değerleri değil)."""
        return cls(id=user["id"], account_type=user["account_type"], display_name=display_name(user), avatar_url=photo_url(user["avatar_path"]),
                   email_verified=is_verified(user, "email"), phone_verified=is_verified(user, "phone"),
                   edu_verified=is_verified(user, "edu"), identity_verified=is_verified(user, "identity"),
                   is_admin=user["role"] == "ADMIN", points=user["points"], member_since=user["created_at"])


# --- yönetici ---

class AdminUserOut(BaseModel):
    """Yönetici paneli kullanıcı satırı: yöneticiye tam telefon ve kimlik başvuru bilgileri açılır."""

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
    """Yöneticinin kimlik başvurusu kararı. Ret notu kullanıcıya bildirim olarak gider."""

    decision: Literal["APPROVE", "REJECT"]
    note: str | None = Field(default=None, max_length=300)


class RoleChangeIn(BaseModel):
    """Yöneticinin başka bir kullanıcıya ADMIN verme (ADMIN) veya alma (USER) isteği."""

    role: Literal["USER", "ADMIN"]


class StatusChangeIn(BaseModel):
    """Yöneticinin hesabı askıya alma veya yeniden açma isteği."""

    status: Literal["ACTIVE", "SUSPENDED"]
    reason: str | None = Field(default=None, max_length=300)
