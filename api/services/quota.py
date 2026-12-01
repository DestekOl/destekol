"""Haftalık başvuru kotası: bir kişinin kayan 7 günlük pencerede en çok kaç şey isteyebileceğini sınırlar.

Katman: servis. İstemek (ihtiyaç ilanı açmak, eşya talep etmek) sınırlıdır, vermek sınırsızdır. Amaç, toplu talep yağmurunu ve
istismarı önlemektir. Kullanan: api/services/listings.py ve requests.py.
"""
from __future__ import annotations

from datetime import timedelta

from api.core.clock import from_text, to_text, utcnow
from api.core.context import Ctx
from api.core.errors import AppError
from api.repositories import quota as repo
from api.schemas.accounts import is_verified
from api.schemas.listings import QuotaOut


def usage(ctx: Ctx, user: dict) -> QuotaOut:
    """Kişinin kota durumu: kullanılan, üst sınır, kalan ve (doluysa) bir hakkın yenileneceği an."""
    settings = ctx.settings
    # Kimliği onaylı hesap daha yüksek hak alır: sahte hesap açmak zorlaştığı için kötüye kullanmanın bedeli artar.
    limit = settings.weekly_quota_identity if is_verified(user, "identity") else settings.weekly_quota_basic
    length = timedelta(days=settings.quota_window_days)
    window = repo.window(ctx.conn, user["id"], to_text(utcnow() - length))
    # Kota dolduysa en eski kullanım pencereden çıkınca bir hak yenilenir. İstemciye bu an gösterilir.
    full = window["used"] >= limit
    return QuotaOut(used=window["used"], limit=limit, remaining=max(0, limit - window["used"]),
                    window_days=settings.quota_window_days,
                    next_slot_at=from_text(window["oldest"]) + length if full else None)


def consume(ctx: Ctx, user: dict, reason: str, ref_id: int) -> None:
    """Bir başvuru hakkı düşer: kota doluysa 429 verir, değilse kullanımı kaydeder. Çağıranın işlemi içinde çalışır.

    İşlem sonradan geri alınırsa kayıt da geri alınır, yani başarısız bir istek hak harcatmaz."""
    if usage(ctx, user).remaining <= 0:
        raise AppError("quota.exceeded", 429, days=ctx.settings.quota_window_days)
    repo.add(ctx.conn, user["id"], reason, ref_id)
