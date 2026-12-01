"""Güven katmanı şemaları: değerlendirme, rozet, profil, şikayet, bildirim ve denetim kaydı.

Katman: şema (Pydantic). Yönetici ve denetim cevapları ayrıntılıdır, herkese açık profil cevapları yalnız
kısaltılmış ad ve doğrulama durumu içerir.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from api.core.text import display_name
from api.schemas.accounts import PublicUserOut


class RatingIn(BaseModel):
    """Teslimden sonra karşı tarafa 1-5 arası puan ve isteğe bağlı yorum."""

    score: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=400)


class RatingOut(BaseModel):
    """Değerlendirme cevabı. Değerlendirenin adı kısaltılmış gösterilir."""

    id: int
    score: int
    comment: str
    rater_name: str
    created_at: datetime

    @classmethod
    def build(cls, row: dict | None) -> "RatingOut | None":
        """Satırdan cevabı kurar. Henüz değerlendirme yoksa (satır None) None döner."""
        if row is None:
            return None
        return cls(id=row["id"], score=row["score"], comment=row["comment"], rater_name=display_name(row),
                   created_at=row["created_at"])


class RequestRatingsOut(BaseModel):
    """Bir talepteki iki yönlü değerlendirme durumu: benimki, karşı tarafınki ve değerlendirebilir miyim."""

    can_rate: bool
    mine: RatingOut | None
    theirs: RatingOut | None


class BadgeOut(BaseModel):
    """Kazanılmış rozet: kodu ve kazanma anı. Etiket ve simge /meta kataloğundadır."""

    code: str
    awarded_at: datetime


class RatingSummary(BaseModel):
    """Puan ortalaması ve değerlendirme sayısı. Hiç değerlendirme yoksa average None'dır."""

    average: float | None
    count: int


class ProfileOut(BaseModel):
    """Herkese açık profil sayfası: kişi, puan özeti, bağış sayıları, rozetler ve son yorumlar."""

    user: PublicUserOut
    rating: RatingSummary
    given: int
    received: int
    badges: list[BadgeOut]
    recent_ratings: list[RatingOut]


class ReportIn(BaseModel):
    """Şikayet gövdesi. target_type ve target_id şikayet edilen ilan veya kullanıcıyı gösterir."""

    target_type: Literal["LISTING", "USER"]
    target_id: int
    reason: Literal["FRAUD", "INAPPROPRIATE", "NO_SHOW", "SPAM", "OTHER"]
    details: str = Field(default="", max_length=1000)


class ReportCreated(BaseModel):
    """Oluşturulan şikayetin id'si."""

    id: int


class ReportOut(BaseModel):
    """Yönetici panelindeki şikayet satırı. subject_open_reports: şikayet edilen kişinin açık şikayet sayısı."""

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
    """Yöneticinin şikayet kararı: çözüldü veya reddedildi, kısa not zorunlu."""

    status: Literal["RESOLVED", "DISMISSED"]
    note: str = Field(min_length=2, max_length=300)


class NotificationOut(BaseModel):
    """Gelen kutusu bildirimi. read_at None ise okunmamıştır."""

    id: int
    kind: str
    title: str
    body: str
    target_type: str | None
    target_id: int | None
    read_at: datetime | None
    created_at: datetime


class UnreadOut(BaseModel):
    """Okunmamış bildirim sayısı (rozet için)."""

    count: int


class AuditOut(BaseModel):
    """Denetim kaydı satırı. detail, olayın ayrıntısını anahtar/değer olarak taşır (JSON)."""

    id: int
    action: str
    actor_id: int | None
    actor_name: str | None
    detail: dict[str, Any]
    ip_address: str | None
    created_at: datetime
