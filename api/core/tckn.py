"""T.C. kimlik numarası checksum. Catches typos and invented numbers; it does not prove the number exists.

Proving ownership needs NVI (KPSPublic) or e-Devlet integration; here an admin reviews each request.
"""
from __future__ import annotations


def is_valid_tckn(value: str) -> bool:
    if len(value) != 11 or not value.isdigit() or value[0] == "0":
        return False
    d = [int(c) for c in value]
    odd = d[0] + d[2] + d[4] + d[6] + d[8]
    even = d[1] + d[3] + d[5] + d[7]
    if (odd * 7 - even) % 10 != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


def mask_tckn(value: str) -> str:
    return f"{'*' * 9}{value[-2:]}"
