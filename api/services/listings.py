from __future__ import annotations

import math
from datetime import datetime, timedelta

from api.core.clock import now_text, to_text, utcnow
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.geo import haversine_km
from api.core.text import fold, squeeze
from api.repositories import listings as repo
from api.repositories import tags as tags_repo
from api.schemas.listings import ListingIn, ListingOut, ListingPage, ListingUpdate, Tag
from api.services import addresses, audit, categories, quota, requests

KM_PER_DEGREE = 111.0


# --- output ---

def out_many(ctx: Ctx, rows: list[dict], viewer: dict | None,
             distances: dict[int, float | None] | None = None) -> list[ListingOut]:
    tags = tags_repo.for_listings(ctx.conn, [r["id"] for r in rows])
    decimals = ctx.settings.public_coord_decimals
    return [ListingOut.build(r, tags[r["id"]], viewer=viewer, decimals=decimals,
                             distance_km=(distances or {}).get(r["id"])) for r in rows]


def out(ctx: Ctx, listing_id: int, viewer: dict | None) -> ListingOut:
    return out_many(ctx, [get(ctx, listing_id)], viewer)[0]


def get(ctx: Ctx, listing_id: int) -> dict:
    listing = repo.get(ctx.conn, listing_id)
    if listing is None:
        raise AppError("listing.not_found", 404)
    return listing


def visible(ctx: Ctx, listing_id: int, viewer: dict | None) -> ListingOut:
    """Unapproved and removed listings exist only for their owner and admins."""
    listing = get(ctx, listing_id)
    privileged = viewer is not None and (viewer["id"] == listing["owner_id"] or viewer["role"] == "ADMIN")
    if not privileged and (listing["status"] == "REMOVED" or listing["review_status"] != "APPROVED"):
        raise AppError("listing.not_found", 404)
    return out(ctx, listing_id, viewer)


def mine(ctx: Ctx, user: dict, status: str | None) -> list[ListingOut]:
    return out_many(ctx, repo.for_owner(ctx.conn, user["id"], status), user)


def search(ctx: Ctx, viewer: dict | None, *, lat: float | None, lon: float | None, radius_km: float | None,
           limit: int, offset: int, tags: list[str], **filters) -> ListingPage:
    near = lat is not None and lon is not None
    box = _bounding_box(lat, lon, radius_km) if near and radius_km else None
    pairs = [tuple(fold(squeeze(part)) for part in tag.split(":", 1)) for tag in tags if ":" in tag]
    rows = repo.feed(ctx.conn, now_text(), box=box, tags=pairs, **filters)
    distances: dict[int, float | None] = {}
    if near:
        decimals = ctx.settings.public_coord_decimals
        for row in rows:
            # From the rounded public point: exact coordinates must not leak through the distance.
            distances[row["id"]] = haversine_km(lat, lon, round(row["latitude"], decimals),
                                                round(row["longitude"], decimals))
        rows.sort(key=lambda r: distances[r["id"]])
        if radius_km:
            rows = [r for r in rows if distances[r["id"]] <= radius_km]
    return ListingPage(items=out_many(ctx, rows[offset:offset + limit], viewer, distances), total=len(rows))


def _bounding_box(lat: float, lon: float, radius_km: float) -> tuple[float, float, float, float]:
    """Index-friendly prefilter; the exact circle is checked afterwards."""
    # One extra kilometre: rounding the public point can move it closer than the real one.
    reach = radius_km + 1
    dlat = reach / KM_PER_DEGREE
    dlon = reach / (KM_PER_DEGREE * max(math.cos(math.radians(lat)), 0.01))
    return lat - dlat, lat + dlat, lon - dlon, lon + dlon


# --- owner actions ---

def own_editable(ctx: Ctx, user: dict, listing_id: int) -> dict:
    listing = get(ctx, listing_id)
    if listing["owner_id"] != user["id"]:
        raise AppError("listing.not_owner", 403)
    if listing["status"] not in ("ACTIVE", "EXHAUSTED"):
        raise AppError("listing.not_editable", 409)
    return listing


def _expiry(ctx: Ctx, perishable: bool, requested: datetime | None) -> str:
    settings, now = ctx.settings, utcnow()
    lifetime = timedelta(hours=settings.perishable_ttl_hours) if perishable else timedelta(days=settings.listing_ttl_days)
    if requested is None:
        return to_text(now + lifetime)
    if requested < now + timedelta(minutes=settings.min_lifetime_minutes):
        raise AppError("listing.bad_expiry", 422, minutes=settings.min_lifetime_minutes)
    return to_text(min(requested, now + lifetime))


def _pairs(ctx: Ctx, tags: list[Tag]) -> list[tuple[str, str]]:
    pairs = list(dict.fromkeys((t.key, t.value) for t in tags))
    limit = ctx.settings.max_tags_per_listing
    if len(pairs) > limit:
        raise AppError("listing.too_many_tags", 422, limit=limit)
    return pairs


def review_state(ctx: Ctx) -> dict:
    return {"review_status": "PENDING" if ctx.settings.review_required else "APPROVED", "review_note": None,
            "reviewed_by": None, "reviewed_at": None}


def create(ctx: Ctx, user: dict, data: ListingIn) -> ListingOut:
    category = categories.active_by_code(ctx, data.category)
    if category["perishable"] and data.kind == "OFFER" and not data.hygiene_confirmed:
        raise AppError("listing.hygiene_required", 422)
    address = addresses.own(ctx, user, data.address_id)
    with transaction(ctx.conn):
        limit = ctx.settings.max_open_listings
        if len(repo.open_ids(ctx.conn, user["id"])) >= limit:
            raise AppError("listing.too_many_open", 409, limit=limit)
        listing_id = repo.create(
            ctx.conn, owner_id=user["id"], kind=data.kind, category_id=category["id"], title=squeeze(data.title),
            description=data.description.strip(), condition=None if category["perishable"] else data.condition,
            total_quantity=data.quantity, remaining_quantity=data.quantity, hygiene_confirmed=data.hygiene_confirmed,
            address_id=address["id"], **{k: address[k] for k in ("city", "district", "latitude", "longitude")},
            expires_at=_expiry(ctx, category["perishable"], data.expires_at), **review_state(ctx))
        tags_repo.replace_for_listing(ctx.conn, listing_id, _pairs(ctx, data.tags))
        # Asking for something consumes the weekly quota; giving something away never does.
        if data.kind == "NEED":
            quota.consume(ctx, user, "NEED_LISTING", listing_id)
        audit.record(ctx, user["id"], "listing.created", listing_id=listing_id, kind=data.kind, category=data.category)
    return out(ctx, listing_id, user)


def update(ctx: Ctx, user: dict, listing_id: int, data: ListingUpdate) -> ListingOut:
    values = {k: v for k, v in data.model_dump(exclude={"quantity", "tags"}).items() if v is not None}
    with transaction(ctx.conn):
        listing = own_editable(ctx, user, listing_id)
        content_changed = bool(values) or data.tags is not None
        if data.quantity is not None:
            reserved = listing["total_quantity"] - listing["remaining_quantity"]
            if data.quantity < max(reserved, 1):
                raise AppError("listing.quantity_below_reserved", 409, reserved=reserved)
            values |= {"total_quantity": data.quantity, "remaining_quantity": data.quantity - reserved}
        if data.tags is not None:
            tags_repo.replace_for_listing(ctx.conn, listing_id, _pairs(ctx, data.tags))
        if content_changed:
            # Otherwise an approved listing could be rewritten into something no admin has seen.
            values |= review_state(ctx)
        repo.update(ctx.conn, listing_id, **values, updated_at=now_text())
        audit.record(ctx, user["id"], "listing.updated", listing_id=listing_id,
                     fields=sorted(data.model_dump(exclude_none=True)))
    return out(ctx, listing_id, user)


def close(ctx: Ctx, user: dict, listing_id: int) -> ListingOut:
    with transaction(ctx.conn):
        own_editable(ctx, user, listing_id)
        end(ctx, listing_id, "CLOSED", None)
        requests.end_pending(ctx, listing_id, "LISTING_CLOSED")
        audit.record(ctx, user["id"], "listing.closed", listing_id=listing_id)
    return out(ctx, listing_id, user)


def end(ctx: Ctx, listing_id: int, status: str, reason: str | None) -> None:
    repo.update(ctx.conn, listing_id, status=status, status_reason=reason, updated_at=now_text())
