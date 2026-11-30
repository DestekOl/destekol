from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Query, UploadFile

from api.routers.deps import CtxDep, UserDep, VerifiedDep, ViewerDep
from api.schemas.common import Kind, ListingStatus
from api.schemas.listings import CategoryOut, ListingIn, ListingOut, ListingPage, ListingUpdate, QuotaOut, TagUse
from api.services import categories, listings, photos, quota

router = APIRouter(tags=["listings"])


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(ctx: CtxDep):
    return categories.all_rows(ctx)


@router.get("/tags", response_model=list[TagUse])
def popular_tags(ctx: CtxDep, category: str | None = None, key: str | None = None):
    """Most used tags, for suggestions in the listing form and filters."""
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
    return listings.search(ctx, viewer, kind=kind, category=category, city=city, q=q, tags=tag, lat=lat, lon=lon,
                           radius_km=radius_km, owner_id=owner_id, limit=limit, offset=offset)


@router.get("/listings/mine", response_model=list[ListingOut])
def mine(ctx: CtxDep, user: UserDep, status: ListingStatus | None = None):
    return listings.mine(ctx, user, status)


@router.get("/quota", response_model=QuotaOut)
def my_quota(ctx: CtxDep, user: UserDep):
    return quota.usage(ctx, user)


@router.get("/listings/{listing_id}", response_model=ListingOut)
def detail(listing_id: int, ctx: CtxDep, viewer: ViewerDep):
    return listings.visible(ctx, listing_id, viewer)


@router.post("/listings", response_model=ListingOut, status_code=201)
def create(data: ListingIn, ctx: CtxDep, user: VerifiedDep):
    return listings.create(ctx, user, data)


@router.patch("/listings/{listing_id}", response_model=ListingOut)
def update(listing_id: int, data: ListingUpdate, ctx: CtxDep, user: UserDep):
    return listings.update(ctx, user, listing_id, data)


@router.post("/listings/{listing_id}/close", response_model=ListingOut)
def close(listing_id: int, ctx: CtxDep, user: UserDep):
    return listings.close(ctx, user, listing_id)


@router.post("/listings/{listing_id}/photo", response_model=ListingOut)
def upload_photo(listing_id: int, ctx: CtxDep, user: UserDep, photo: Annotated[UploadFile, File()]):
    # Read one byte past the limit so an oversized file is rejected without loading all of it.
    data = photo.file.read(ctx.settings.max_upload_bytes + 1)
    return photos.save(ctx, user, listing_id, data)
