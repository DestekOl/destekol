"""T.C. kimlik numarası sağlama toplamı (checksum) doğrulaması.

Yazım hatalarını ve uydurma numaraları yakalar, ama numaranın gerçekten var olduğunu kanıtlamaz.
Sahiplik kanıtı NVİ (KPSPublic) veya e-Devlet entegrasyonu ister, bu projede onun yerine her başvuruyu bir yönetici inceler.
Katman: çekirdek. Kullanan: api/services/identity.py.
"""
from __future__ import annotations


def is_valid_tckn(value: str) -> bool:
    """11 hane, ilki sıfır değil, 10. ve 11. haneler algoritmadaki iki sağlama kuralına uymalı."""
    if len(value) != 11 or not value.isdigit() or value[0] == "0":
        return False
    d = [int(c) for c in value]
    # 10. hane: tek sıradaki 5 hanenin toplamının 7 katı eksi çift sıradaki 4 hanenin toplamı, mod 10.
    odd = d[0] + d[2] + d[4] + d[6] + d[8]
    even = d[1] + d[3] + d[5] + d[7]
    if (odd * 7 - even) % 10 != d[9]:
        return False
    # 11. hane: ilk on hanenin toplamının birler basamağı.
    return sum(d[:10]) % 10 == d[10]


def mask_tckn(value: str) -> str:
    """Yalnız son iki hane görünür: *********01. Maskeli hali ekranda gösterilir, tam numara saklanmaz."""
    return f"{'*' * 9}{value[-2:]}"
