"""Zaman yardımcıları: bütün sistem zamanı UTC ve tek biçimli metin olarak tutar.

Katman: çekirdek. Veritabanındaki DEFAULT zaman damgasıyla (strftime) birebir aynı biçimi üretir, böylece Python'da
yazılan ve SQL'in yazdığı zamanlar metin olarak karşılaştırılabilir.
"""
from __future__ import annotations

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Şu anki zaman (saat dilimi UTC). Saat dilimsiz datetime kullanılmaz: karşılaştırmada hata çıkarır."""
    return datetime.now(timezone.utc)


def to_text(value: datetime) -> str:
    """SQL varsayılanlarıyla aynı sabit genişlikli biçim (milisaniyeli, Z ile biten): metin olarak doğru sıralanır."""
    value = value.astimezone(timezone.utc)
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{value.microsecond // 1000:03d}Z"


def from_text(value: str) -> datetime:
    """Veritabanındaki zaman metnini datetime nesnesine çevirir (to_text işleminin tersi)."""
    return datetime.fromisoformat(value)


def now_text() -> str:
    """Şimdiki zamanı veritabanı biçiminde metin olarak verir; INSERT ve UPDATE sorgularında kullanılır."""
    return to_text(utcnow())
