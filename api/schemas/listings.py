"""İlan, kategori, etiket ve kota şemaları (istek ve cevap gövdeleri).

Katman: şema (Pydantic). ListingOut.build, aynı satırı bakana göre farklı gösterir: ilan sahibi ve yöneticiler tam
konumu görür, diğerleri yuvarlanmış konumu (ev adresi sızmasın diye).
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, model_validator

from api.core.text import display_name, fold, squeeze
from api.schemas.common import AccountType, Condition, Kind, ListingStatus, Moment, ReviewStatus

# Etiketler küçük harfe çevrilip kaydedilir: "Siyah" ile "siyah" aynı etikettir (Türkçe harflere duyarlı fold).
TagText = Annotated[str, AfterValidator(lambda v: fold(squeeze(v))), Field(min_length=1)]


class CategoryIn(BaseModel):
    """Kategori oluşturma gövdesi (yönetici). code büyük harfli kısa kimliktir, ör. FOOD."""

    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]{1,23}$")
    name: str = Field(min_length=2, max_length=60)
    description: str = Field(default="", max_length=200)
    icon: str = Field(default="box", max_length=40)
    perishable: bool = False
    # Eşyanın durumu (Yeni, İyi...) bu kategoride sorulsun mu? Kapalıysa ilanda durum hep boş kalır.
    uses_condition: bool = True
    active: bool = True
    sort_order: int = Field(default=100, ge=0, le=1000)


class CategoryOut(CategoryIn):
    """Kategori cevabı: CategoryIn alanları artı id."""

    id: int


class Tag(BaseModel):
    """Anahtar/değer etiketi, ör. renk=siyah. Anahtarda iki nokta olamaz (filtre ve gösterimde anahtar:değer biçimi kullanıldığı için)."""

    key: TagText = Field(max_length=30, pattern=r"^[^:]*[^:\s][^:]*$")
    value: TagText = Field(max_length=60, pattern=r"\S")


class TagUse(BaseModel):
    """Etiketin kaç ilanda kullanıldığı (etiket önerileri için)."""

    key: str
    value: str
    uses: int


class ListingIn(BaseModel):
    """Yeni ilan gövdesi. Aynı gövde hem bağış (OFFER) hem ihtiyaç (NEED) ilanı için kullanılır."""

    kind: Kind
    category: str
    title: str = Field(min_length=3, max_length=120, pattern=r"\S.*\S")
    description: str = Field(default="", max_length=2000)
    condition: Condition | None = None
    quantity: int = Field(default=1, ge=1, le=100)
    # Sınırsız adet (yalnız OFFER). True ise quantity yok sayılır; stok düşmez, ilan tükenmez.
    unlimited: bool = False
    tags: list[Tag] = []
    address_id: int
    hygiene_confirmed: bool = False
    # İsteğe bağlı daha erken bitiş (ör. bugün tüketilmesi gereken yemek). Kategorinin ömrünü aşamaz.
    expires_at: Moment | None = None


class ListingUpdate(BaseModel):
    """İlan düzenleme gövdesi. Yalnız gönderilen alanlar değişir. Tür, kategori ve adres değiştirilemez."""

    title: str | None = Field(default=None, min_length=3, max_length=120, pattern=r"\S.*\S")
    description: str | None = Field(default=None, max_length=2000)
    condition: Condition | None = None
    quantity: int | None = Field(default=None, ge=1, le=100)
    tags: list[Tag] | None = None


class OwnerOut(BaseModel):
    """İlan sahibinin herkese açık özeti (tam ad yerine kısaltılmış ad)."""

    id: int
    account_type: str
    display_name: str
    identity_verified: bool
    edu_verified: bool
    points: int
    # Profil resminin /uploads/... adresi; yoksa None (istemci baş harfleri gösterir).
    avatar_url: str | None
    # Yönetici rozeti ("Yönetici") için.
    is_admin: bool


class ListingOut(BaseModel):
    """İlan cevabı: ilan, kategori adı, etiketler, sahibi ve bakana göre ayarlanmış konum."""

    id: int
    kind: Kind
    category: str
    category_name: str
    title: str
    description: str
    condition: Condition | None
    total_quantity: int
    remaining_quantity: int
    # Sınırsız bağış ilanı: istemci "21 / 21 adet" yerine "Sınırsız" gösterir (adet alanları 100 sabittir).
    unlimited: bool
    tags: list[Tag]
    hygiene_confirmed: bool
    city: str
    district: str
    # Sahibi ve yöneticiler dışında herkese yuvarlanmış koordinat gider (settings.public_coord_decimals).
    # approximate=true, istemciye konumun kaba olduğunu söyler.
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
    # Bakan kişi ilanın sahibi mi? İstemci düzenle ve kapat düğmelerini buna göre gösterir.
    is_mine: bool

    @classmethod
    def build(cls, row: dict, tags: list[dict], *, viewer: dict | None, decimals: int,
              distance_km: float | None = None) -> "ListingOut":
        """Veritabanı satırı ve etiketlerinden cevabı kurar. viewer None ise misafirdir, konum yuvarlanır."""
        mine = viewer is not None and viewer["id"] == row["owner_id"]
        exact = mine or (viewer is not None and viewer["role"] == "ADMIN")
        lat, lon = row["latitude"], row["longitude"]
        if not exact:
            lat, lon = round(lat, decimals), round(lon, decimals)
        # v_listings görünümünden gelen owner_* sütunlarını owner sözlüğüne toplar (owner_first_name -> first_name).
        owner = {k.removeprefix("owner_"): v for k, v in row.items() if k.startswith("owner_")}
        copied = ("id", "kind", "category_name", "title", "description", "condition", "total_quantity",
                  "remaining_quantity", "unlimited", "hygiene_confirmed", "city", "district", "review_status", "review_note",
                  "status", "status_reason", "expires_at", "created_at")
        return cls(
            **{k: row[k] for k in copied}, category=row["category_code"], tags=tags, latitude=lat, longitude=lon,
            approximate=not exact, distance_km=round(distance_km, 2) if distance_km is not None else None,
            photo_url=photo_url(row["photo_path"]), is_mine=mine,
            owner=OwnerOut(id=owner["id"], account_type=owner["account_type"], display_name=display_name(owner),
                           identity_verified=owner["identity_status"] == "APPROVED",
                           edu_verified=owner["edu_verified_at"] is not None, points=owner["points"],
                           avatar_url=photo_url(owner["avatar_path"]), is_admin=owner["role"] == "ADMIN"),
        )


def photo_url(path: str | None) -> str | None:
    """Veritabanındaki dosya yolunu istemcinin açabileceği /uploads/... adresine çevirir."""
    return f"/uploads/{path}" if path else None


class ListingPage(BaseModel):
    """Sayfalanmış ilan listesi: sayfadaki ilanlar ve toplam sonuç sayısı."""

    items: list[ListingOut]
    total: int


class ReviewIn(BaseModel):
    """Yöneticinin ilan kararı. Reddederken gerekçe zorunludur (serviste denetlenir)."""

    decision: Literal["APPROVE", "REJECT"]
    note: str | None = Field(default=None, max_length=300)


class RemoveIn(BaseModel):
    """Yöneticinin ilanı kaldırma gerekçesi. Gerekçe sahibine bildirilir ve denetim kaydına yazılır."""

    reason: str = Field(min_length=3, max_length=300)


class QuotaOut(BaseModel):
    """Bir işlemin haftalık kota durumu. limit ve remaining None ise işlem sınırsızdır (unlimited true).
    next_slot_at: kota dolduysa bir hakkın ne zaman yenileneceği."""

    used: int
    limit: int | None
    remaining: int | None
    unlimited: bool
    window_days: int
    next_slot_at: datetime | None


class QuotaStateOut(BaseModel):
    """Kişinin işlem başına kotası: donation = bağış ilanı açmak, request = ihtiyaç ilanı açmak ve talep göndermek."""

    donation: QuotaOut
    request: QuotaOut


QuotaAction = Literal["DONATION", "REQUEST"]
# Üst sınır, yönetici yanlışlıkla çok büyük sayı yazmasın diye (veritabanındaki CHECK ile aynı).
QUOTA_MAX = 1000


class QuotaLimitCell(BaseModel):
    """Limit matrisinin bir hücresi: hesap türü x işlem. weekly_limit None sınırsız, 0 kapalı demektir."""

    account_type: AccountType
    action: QuotaAction
    weekly_limit: int | None = Field(ge=0, le=QUOTA_MAX)


class QuotaLimitsOut(BaseModel):
    """Yöneticiye gösterilen limit ayarları: dört hücre ve kimliği onaylı hesaba eklenen hak sayısı."""

    limits: list[QuotaLimitCell]
    identity_bonus: int


class QuotaLimitsIn(BaseModel):
    """Limit güncelleme gövdesi. Yalnız gönderilen hücreler değişir; identity_bonus gönderilmezse değişmez."""

    limits: list[QuotaLimitCell] = Field(default_factory=list, max_length=4)
    identity_bonus: int | None = Field(default=None, ge=0, le=QUOTA_MAX)

    @model_validator(mode="after")
    def _no_duplicates(self) -> "QuotaLimitsIn":
        """Aynı hücre iki kez gönderilemez (hangisinin geçerli olduğu belirsiz kalır)."""
        cells = [(c.account_type, c.action) for c in self.limits]
        if len(set(cells)) != len(cells):
            raise ValueError("duplicate cell")
        return self
