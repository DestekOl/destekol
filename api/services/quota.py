"""Haftalık başvuru kotası: bir kişinin kayan 7 günlük pencerede bağış ilanı açabileceği ve bir şey isteyebileceği sayıyı sınırlar.

Katman: servis. İki işlem ayrı sayılır: DONATION (bağış ilanı açmak) ve REQUEST (ihtiyaç ilanı açmak, eşya talep etmek).
Limitler hesap türüne (Kişisel, Kurumsal) göre yöneticinin ayarladığı değerlerdir; boş limit sınırsız demektir. Amaç, toplu
talep yağmurunu ve istismarı önlemektir. Kullanan: api/services/listings.py, requests.py ve yönetici router'ı.
"""
from __future__ import annotations

from datetime import timedelta

from api.core.clock import from_text, to_text, utcnow
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.repositories import quota as repo
from api.schemas.accounts import is_verified
from api.schemas.listings import QuotaLimitCell, QuotaLimitsIn, QuotaLimitsOut, QuotaOut, QuotaStateOut
from api.services import audit

# Kota dolunca verilen hata anahtarı, işleme göre.
_EXCEEDED = {"DONATION": "quota.donation_exceeded", "REQUEST": "quota.exceeded"}


def limit_for(ctx: Ctx, user: dict, action: str) -> int | None:
    """Kişinin bu işlemdeki haftalık üst sınırı; None sınırsız."""
    base = repo.limit_of(ctx.conn, user["account_type"], action)
    if base is None:
        return None
    # Kimliği onaylı hesap daha yüksek hak alır: sahte hesap açmak zorlaştığı için kötüye kullanmanın bedeli artar.
    return base + repo.identity_bonus(ctx.conn) if is_verified(user, "identity") else base


def usage(ctx: Ctx, user: dict, action: str) -> QuotaOut:
    """Kişinin bu işlemdeki kota durumu: kullanılan, üst sınır, kalan ve (doluysa) bir hakkın yenileneceği an."""
    days = ctx.settings.quota_window_days
    limit = limit_for(ctx, user, action)
    length = timedelta(days=days)
    window = repo.window(ctx.conn, user["id"], to_text(utcnow() - length), action)
    if limit is None:
        return QuotaOut(used=window["used"], limit=None, remaining=None, unlimited=True, window_days=days,
                        next_slot_at=None)
    # Kota dolduysa en eski kullanım pencereden çıkınca bir hak yenilenir. İstemciye bu an gösterilir.
    full = window["used"] >= limit
    return QuotaOut(used=window["used"], limit=limit, remaining=max(0, limit - window["used"]), unlimited=False,
                    window_days=days, next_slot_at=from_text(window["oldest"]) + length if full and window["oldest"] else None)


def state(ctx: Ctx, user: dict) -> QuotaStateOut:
    """İki işlemin kota durumu birlikte."""
    return QuotaStateOut(donation=usage(ctx, user, "DONATION"), request=usage(ctx, user, "REQUEST"))


def consume(ctx: Ctx, user: dict, reason: str, ref_id: int) -> None:
    """Bir hak düşer: kota doluysa 429 verir, değilse kullanımı kaydeder. Çağıranın işlemi içinde çalışır.

    reason, hangi işleme sayılacağını belirler (OFFER_LISTING bağış; NEED_LISTING ve REQUEST isteme). Sınırsız işlemde de
    kullanım yazılır: yönetici sonradan limit koyarsa geçmiş kullanım hesaba katılır.
    İşlem sonradan geri alınırsa kayıt da geri alınır, yani başarısız bir istek hak harcatmaz."""
    action = repo.action_of(reason)
    current = usage(ctx, user, action)
    if not current.unlimited and current.remaining <= 0:
        raise AppError(_EXCEEDED[action], 429, days=ctx.settings.quota_window_days)
    repo.add(ctx.conn, user["id"], reason, ref_id)


# --- yönetici ayarları ---

def limit_matrix(ctx: Ctx) -> dict[str, dict[str, int | None]]:
    """{hesap türü: {işlem: limit}} (istemci kataloğu için). None sınırsız."""
    matrix: dict[str, dict[str, int | None]] = {}
    for row in repo.limits(ctx.conn):
        matrix.setdefault(row["account_type"], {})[row["action"]] = row["weekly_limit"]
    return matrix


def identity_bonus(ctx: Ctx) -> int:
    """Kimliği onaylı hesaba eklenen hak sayısı."""
    return repo.identity_bonus(ctx.conn)


def settings_view(ctx: Ctx) -> QuotaLimitsOut:
    """Yönetici ekranı için bütün hücreler ve kimlik bonusu."""
    return QuotaLimitsOut(limits=[QuotaLimitCell(**row) for row in repo.limits(ctx.conn)],
                          identity_bonus=repo.identity_bonus(ctx.conn))


def update_settings(ctx: Ctx, admin: dict, data: QuotaLimitsIn) -> QuotaLimitsOut:
    """Gönderilen hücreleri ve bonusu günceller; değişenler denetim kaydına (önceki ve yeni değerle) yazılır."""
    with transaction(ctx.conn):
        before = {(r["account_type"], r["action"]): r["weekly_limit"] for r in repo.limits(ctx.conn)}
        old_bonus = repo.identity_bonus(ctx.conn)
        changes = []
        for cell in data.limits:
            old = before[(cell.account_type, cell.action)]
            if old != cell.weekly_limit:
                repo.set_limit(ctx.conn, cell.account_type, cell.action, cell.weekly_limit)
                changes.append({"account_type": cell.account_type, "action": cell.action, "from": old,
                                "to": cell.weekly_limit})
        if data.identity_bonus is not None and data.identity_bonus != old_bonus:
            repo.set_identity_bonus(ctx.conn, data.identity_bonus)
            changes.append({"identity_bonus": True, "from": old_bonus, "to": data.identity_bonus})
        if changes:
            audit.record(ctx, admin["id"], "quota.limits_changed", changes=changes)
    return settings_view(ctx)
