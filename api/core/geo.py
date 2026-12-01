"""Coğrafi hesaplar: iki nokta arası uzaklık ve orta nokta.

Katman: çekirdek. İlanları yakınlığa göre sıralamak ve buluşma için iki kişiye ortak güvenli nokta önermek
için kullanılır. Harici harita servisi gerekmez.
"""
from __future__ import annotations

import math

# Dünyanın ortalama yarıçapı (kilometre).
_EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine formülüyle iki nokta arasındaki kuş uçuşu uzaklık (km). Şehir ölçeğinde hata %0,5'in altındadır."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * _EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def midpoint(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[float, float]:
    """Basit aritmetik orta nokta. Aynı şehirdeki iki kişi için yeterince doğrudur, küre eğriliği hesaba katılmaz."""
    return (lat1 + lat2) / 2, (lon1 + lon2) / 2
