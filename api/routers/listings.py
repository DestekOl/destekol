"""İlan uç noktaları: kategoriler, etiketler, ilan arama, ayrıntı, oluşturma, düzenleme, kapatma, fotoğraf ve kota.

Katman: router. Arama ve ayrıntı girişsiz görülebilir. İlan açmak doğrulanmış hesap ister (VerifiedDep).
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Query, UploadFile

from api.routers.deps import CtxDep, UserDep, VerifiedDep, ViewerDep
from api.schemas.common import Kind, ListingStatus
from api.schemas.listings import CategoryOut, ListingIn, ListingOut, ListingPage, ListingUpdate, QuotaStateOut, TagUse
from api.services import categories, listings, photos, quota

# Bütün yollar belgede "listings" grubunda görünür.
router = APIRouter(tags=["listings"])


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(ctx: CtxDep):
    """Aktif kategoriler (ilan formu ve filtre için)."""
    return categories.all_rows(ctx)


@router.get("/tags", response_model=list[TagUse])
def popular_tags(ctx: CtxDep, category: str | None = None, key: str | None = None):
    """En çok kullanılan etiketler: ilan formundaki öneriler ve filtreler için. Kategori ve anahtara göre daraltılabilir."""
    return categories.popular_tags(ctx, category, key)


@router.get("/listings", response_model=ListingPage)
def search(
    ctx: CtxDep,
    viewer: ViewerDep,
    kind: Kind | None = None,
    category: str | None = None,
    city: str | None = None,
    q: str | None = Query(default=None, max_length=80),
    tag: Annotated[list[str], Query(description="key:value, repeatable; all must match")] = [],
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    radius_km: float | None = Query(default=None, gt=0, le=500),
    owner_id: int | None = None,
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """Herkese açık ilan araması: yalnız onaylı, yayında ve süresi dolmamış ilanlar.

    q başlık, açıklama ve etiketlerde arar. tag=renk:siyah biçiminde tekrarlanabilir, hepsi eşleşmelidir.
    lat, lon ve radius_km verilirse yakından uzağa sıralanır ve yarıçap dışındakiler elenir. Konum herkese yuvarlanmış gelir.
    """
    return listings.search(ctx, viewer, kind=kind, category=category, city=city, q=q, tags=tag, lat=lat, lon=lon,
                           radius_km=radius_km, owner_id=owner_id, limit=limit, offset=offset)


@router.get("/listings/mine", response_model=list[ListingOut])
def mine(ctx: CtxDep, user: UserDep, status: ListingStatus | None = None):
    """Kişinin kendi ilanları (onay bekleyen ve kapanmış olanlar dahil)."""
    return listings.mine(ctx, user, status)


@router.get("/quota", response_model=QuotaStateOut)
def my_quota(ctx: CtxDep, user: UserDep):
    """Haftalık kota, işlem başına: bağış ve isteme için kullanılan, kalan (veya sınırsız) ve (doluysa) yenilenme zamanı."""
    return quota.state(ctx, user)


@router.get("/listings/{listing_id}", response_model=ListingOut)
def detail(listing_id: int, ctx: CtxDep, viewer: ViewerDep):
    """İlan ayrıntısı. Onaysız veya kaldırılmış ilan yalnız sahibi ve yöneticiye görünür, diğerlerine 404 döner."""
    return listings.visible(ctx, listing_id, viewer)


@router.post("/listings", response_model=ListingOut, status_code=201)
def create(data: ListingIn, ctx: CtxDep, user: VerifiedDep):
    """İlan oluşturur (bağış veya ihtiyaç). İnceleme açıksa ilan yönetici onayına düşer. İhtiyaç ilanı haftalık kotadan düşer."""
    return listings.create(ctx, user, data)


@router.patch("/listings/{listing_id}", response_model=ListingOut)
def update(listing_id: int, data: ListingUpdate, ctx: CtxDep, user: UserDep):
    """İlanı düzenler (yalnız sahibi). İçerik değişirse ilan yeniden onaya girer."""
    return listings.update(ctx, user, listing_id, data)


@router.post("/listings/{listing_id}/close", response_model=ListingOut)
def close(listing_id: int, ctx: CtxDep, user: UserDep):
    """İlanı kapatır (yalnız sahibi). Bekleyen talepler reddedilir, onaylı anlaşmalar sürer."""
    return listings.close(ctx, user, listing_id)


@router.post("/listings/{listing_id}/photo", response_model=ListingOut)
def upload_photo(listing_id: int, ctx: CtxDep, user: UserDep, photo: Annotated[UploadFile, File()]):
    """İlana fotoğraf yükler (JPG, PNG veya WEBP, boyut sınırlı). İlan yeniden incelemeye girer."""
    # Sınırın bir bayt fazlası okunur: büyük dosya, tamamı belleğe alınmadan reddedilir.
    data = photo.file.read(ctx.settings.max_upload_bytes + 1)
    return photos.save(ctx, user, listing_id, data)
