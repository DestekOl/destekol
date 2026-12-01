"""Adres servisi: kişinin kendi adreslerini yönetir.

Katman: servis. Her işlemde adresin gerçekten çağıran kişiye ait olduğu denetlenir.
"""
from __future__ import annotations

from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.repositories import addresses as repo
from api.schemas.accounts import AddressIn


def for_user(ctx: Ctx, user: dict) -> list[dict]:
    """Kişinin adresleri."""
    return repo.for_user(ctx.conn, user["id"])


def own(ctx: Ctx, user: dict, address_id: int) -> dict:
    """Adresi getirir. Başkasının adresi "bulunamadı" (404) gibi görünür, varlığı sızdırılmaz."""
    address = repo.get(ctx.conn, address_id)
    if address is None or address["user_id"] != user["id"]:
        raise AppError("address.not_found", 404)
    return address


def save(ctx: Ctx, user: dict, data: AddressIn, address_id: int | None = None) -> dict:
    """Adres ekler veya günceller. Kişinin ilk adresi otomatik varsayılan olur."""
    # is_default ayrıca make_default ile ayarlanır: iki varsayılan adres hiçbir zaman bir arada olmasın.
    values = data.model_dump(exclude={"is_default"})
    with transaction(ctx.conn):
        if address_id is None:
            address_id = repo.create(ctx.conn, user_id=user["id"], **values)
        else:
            own(ctx, user, address_id)
            repo.update(ctx.conn, address_id, **values)
        if data.is_default or len(repo.for_user(ctx.conn, user["id"])) == 1:
            repo.make_default(ctx.conn, user["id"], address_id)
    return repo.get(ctx.conn, address_id)


def delete(ctx: Ctx, user: dict, address_id: int) -> None:
    """Adresi siler. Silinen varsayılansa başka bir adres varsayılan olur."""
    with transaction(ctx.conn):
        address = own(ctx, user, address_id)
        repo.delete(ctx.conn, address_id)
        replacement = repo.default(ctx.conn, user["id"])
        if address["is_default"] and replacement:
            repo.make_default(ctx.conn, user["id"], replacement["id"])
