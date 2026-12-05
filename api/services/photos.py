"""İlan fotoğrafı servisi: yükleme, doğrulama ve dosya temizliği.

Katman: servis. Dosyalar veritabanında değil upload_dir klasöründe durur, veritabanında yalnız yolu tutulur.
"""
from __future__ import annotations

import secrets

from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.images import detect_image
from api.repositories import listings as repo
from api.schemas.listings import ListingOut
from api.services import audit, listings

# Fotoğrafların upload_dir altındaki alt klasörü.
PHOTO_FOLDER = "listings"


def store(ctx: Ctx, folder: str, owner_id: int, data: bytes) -> str:
    """Resmi doğrular (boyut ve gerçek resim mi) ve upload_dir/<folder>/ altına yazar; veritabanına yazılacak göreli yolu döndürür.

    İlan fotoğrafı ve profil resmi aynı kuralları paylaşır. Dosya adı sunucuda rastgele üretilir: istemcinin
    gönderdiği ad hiçbir zaman kullanılmaz veya yeniden kullanılmaz."""
    settings = ctx.settings
    if len(data) > settings.max_upload_bytes:
        raise AppError("upload.too_large", 413, mb=settings.max_upload_bytes // (1024 * 1024))
    extension = detect_image(data)
    if extension is None:
        raise AppError("upload.not_image", 415)
    path = f"{folder}/{owner_id}-{secrets.token_hex(8)}{extension}"
    target = settings.upload_dir / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return path


def save(ctx: Ctx, user: dict, listing_id: int, data: bytes) -> ListingOut:
    """Fotoğrafı doğrular (boyut ve gerçek resim mi) ve kaydeder. İlan yeniden incelemeye döner, eski dosya silinir."""
    with transaction(ctx.conn):
        previous = listings.own_editable(ctx, user, listing_id)["photo_path"]
        path = store(ctx, PHOTO_FOLDER, listing_id, data)
        repo.update(ctx.conn, listing_id, photo_path=path, updated_at=now_text(), **listings.review_state(ctx))
        audit.record(ctx, user["id"], "listing.photo_changed", listing_id=listing_id)
    # Eski dosya işlem kaydedildikten sonra silinir: işlem geri alınırsa elde fotoğraf kalmaya devam eder.
    if previous:
        delete_files(ctx, [previous])
    return listings.out(ctx, listing_id, user)


def detach_all(ctx: Ctx, owner_id: int) -> list[str]:
    """Kişinin ilanlarından fotoğraf bağlantısını koparır ve silinecek dosya yollarını döndürür (hesap kapatılırken)."""
    rows = [r for r in repo.for_owner(ctx.conn, owner_id, None) if r["photo_path"]]
    for row in rows:
        repo.update(ctx.conn, row["id"], photo_path=None)
    return [r["photo_path"] for r in rows]


def delete_files(ctx: Ctx, paths: list[str]) -> None:
    """Dosyaları diskten siler. Dosya zaten yoksa hata vermez (missing_ok)."""
    for path in paths:
        (ctx.settings.upload_dir / path).unlink(missing_ok=True)
