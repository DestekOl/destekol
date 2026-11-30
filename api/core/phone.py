from __future__ import annotations

import re

_NON_DIGIT = re.compile(r"\D")


def normalize_tr_mobile(raw: str) -> str | None:
    """Accepts 05XX XXX XX XX, 5XXXXXXXXX or +90 5XX...; returns +905XXXXXXXXX or None."""
    digits = _NON_DIGIT.sub("", raw)
    if digits.startswith("90") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("0"):
        digits = digits[1:]
    if len(digits) != 10 or not digits.startswith("5"):
        return None
    return f"+90{digits}"


def mask_phone(phone: str) -> str:
    return f"{phone[:6]}*****{phone[-2:]}"
