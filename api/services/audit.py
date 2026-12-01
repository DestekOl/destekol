"""Denetim kaydı servisi: kim, ne zaman, ne yaptı sorusunun cevabı.

Katman: servis. Her önemli eylem (kayıt, giriş, onay, kaldırma...) buraya yazılır. Kayıtlar eklenir, asla değiştirilmez
veya silinmez (0007 trigger'ları). Kullanan: neredeyse bütün servisler ve yönetici router'ı.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from api.core.clock import to_text, utcnow
from api.core.context import Ctx
from api.repositories import audit as repo

# Yönetici panosundaki "bu hafta" sayılarının kaç günlük olduğu.
OVERVIEW_DAYS = 7


def record(ctx: Ctx, actor_id: int | None, action: str, **detail: Any) -> None:
    """Denetim satırı yazar. Çağıranın işlemi içinde çalışır: eylem ile kaydı ya birlikte kalıcı olur ya birlikte geri alınır."""
    repo.add(ctx.conn, actor_id, action, detail, ctx.ip)


def recent(ctx: Ctx, action: str | None, limit: int) -> list[dict]:
    """En yeni denetim kayıtları (yönetici ekranı)."""
    return repo.recent(ctx.conn, action, limit)


def overview(ctx: Ctx) -> dict:
    """Yönetici panosu için özet istatistikler (son 7 günlük sayılar dahil)."""
    return repo.overview(ctx.conn, to_text(utcnow() - timedelta(days=OVERVIEW_DAYS)))
