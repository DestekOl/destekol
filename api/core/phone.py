"""Türkiye cep telefonu numarasını tek biçime çevirme.

Katman: çekirdek. Kullanıcı numarayı 0555 123 45 67 gibi serbest yazar. Veritabanında hep +905XXXXXXXXX
saklanır (users.phone CHECK kuralı bu biçimi ister), böylece aynı numara iki farklı yazımla iki hesap açamaz.
"""
from __future__ import annotations

import re

_NON_DIGIT = re.compile(r"\D")


def normalize_tr_mobile(raw: str) -> str | None:
    """05XX XXX XX XX, 5XXXXXXXXX veya +90 5XX... yazımlarını kabul eder, +905XXXXXXXXX döndürür. Geçersizse None."""
    digits = _NON_DIGIT.sub("", raw)
    if digits.startswith("90") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("0"):
        digits = digits[1:]
    if len(digits) != 10 or not digits.startswith("5"):
        return None
    return f"+90{digits}"


def mask_phone(phone: str) -> str:
    """Ekranda göstermek için maskeler: +90555*****67 (ilk 6 ve son 2 karakter görünür)."""
    return f"{phone[:6]}*****{phone[-2:]}"
