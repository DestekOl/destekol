"""Şemalar arasında paylaşılan tipler ve doğrulayıcılar.

Katman: şema (Pydantic). Gelen verinin biçimini API kapısında denetler: sınır dışı enlem, bilinmeyen il,
saat dilimsiz zaman gibi hatalı girdiler servise ulaşmadan 422 ile geri çevrilir. Buradaki Literal değerleri
veritabanındaki CHECK kısıtlarıyla aynıdır; ikisi birbirini tamamlar (API kibar hata verir, CHECK son savunmadır).
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, Field

from api.config.catalog import PROVINCES
from api.core.text import squeeze


def _known_city(value: str) -> str:
    """İl adı catalog.PROVINCES listesinde yoksa reddeder (yazım hatası ve uydurma il engellenir)."""
    if value not in PROVINCES:
        raise ValueError("unknown province")
    return value


# Doğrulanmış il adı.
City = Annotated[str, AfterValidator(_known_city)]
Latitude = Annotated[float, Field(ge=-90, le=90)]
Longitude = Annotated[float, Field(ge=-180, le=180)]
# Saat dilimi bilgisi olmayan zaman belirsizdir (hangi saat?), bu yüzden tahmin edilmez, reddedilir.
Moment = AwareDatetime
# Ad veya soyad: araya sıkışmış fazla boşluklar teke indirilir, 2 ile 60 karakter arası olmalı.
PersonName = Annotated[str, AfterValidator(squeeze), Field(min_length=2, max_length=60)]
Password = Annotated[str, Field(min_length=8, max_length=128)]

# Aşağıdaki Literal tipleri veritabanındaki CHECK (... IN (...)) listeleriyle birebir aynıdır.
Kind = Literal["OFFER", "NEED"]
Condition = Literal["NEW", "LIKE_NEW", "GOOD", "USED"]
ListingStatus = Literal["ACTIVE", "EXHAUSTED", "COMPLETED", "CLOSED", "EXPIRED", "REMOVED"]
ReviewStatus = Literal["PENDING", "APPROVED", "REJECTED"]
RequestStatus = Literal["PENDING", "APPROVED", "REJECTED", "CANCELLED", "DELIVERED"]
IdentityStatus = Literal["NONE", "PENDING", "APPROVED", "REJECTED"]
AccountStatus = Literal["ACTIVE", "SUSPENDED", "DELETED"]
AccountType = Literal["INDIVIDUAL", "ORGANIZATION"]
# Doğrulama kanalı. "reset" (parola sıfırlama) kullanıcıya açık bir kanal olmadığı için burada yoktur.
Channel = Literal["email", "phone", "edu"]
