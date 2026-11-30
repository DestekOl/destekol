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

PHOTO_FOLDER = "listings"


def save(ctx: Ctx, user: dict, listing_id: int, data: bytes) -> ListingOut:
    settings = ctx.settings
    if len(data) > settings.max_upload_bytes:
        raise AppError("upload.too_large", 413, mb=settings.max_upload_bytes // (1024 * 1024))
    extension = detect_image(data)
    if extension is None:
        raise AppError("upload.not_image", 415)
    with transaction(ctx.conn):
        previous = listings.own_editable(ctx, user, listing_id)["photo_path"]
        # Random file name: the server never trusts or reuses the name the client sent.
        path = f"{PHOTO_FOLDER}/{listing_id}-{secrets.token_hex(8)}{extension}"
        target = settings.upload_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        repo.update(ctx.conn, listing_id, photo_path=path, updated_at=now_text(), **listings.review_state(ctx))
        audit.record(ctx, user["id"], "listing.photo_changed", listing_id=listing_id)
    if previous:
        delete_files(ctx, [previous])
    return listings.out(ctx, listing_id, user)


def detach_all(ctx: Ctx, owner_id: int) -> list[str]:
    rows = [r for r in repo.for_owner(ctx.conn, owner_id, None) if r["photo_path"]]
    for row in rows:
        repo.update(ctx.conn, row["id"], photo_path=None)
    return [r["photo_path"] for r in rows]


def delete_files(ctx: Ctx, paths: list[str]) -> None:
    for path in paths:
        (ctx.settings.upload_dir / path).unlink(missing_ok=True)
