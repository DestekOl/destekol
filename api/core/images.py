"""Yüklenen dosyanın gerçekten resim olduğunu "sihirli baytlarından" doğrular.

Katman: çekirdek. Dosya adı ve Content-Type başlığı istemci tarafından yazıldığı için güvenilmezdir: kötü niyetli
biri .exe dosyasına .jpg adı verebilir. Dosyanın ilk baytları ise biçimin kendi imzasını taşır.
Kullanan: api/services/photos.py.
"""
from __future__ import annotations

# Dosya başındaki imzalar ve karşılık gelen uzantı. WEBP imzası iki parçalı olduğu için aşağıda ayrıca denenir.
_SIGNATURES = {
    b"\xff\xd8\xff": ".jpg",
    b"\x89PNG\r\n\x1a\n": ".png",
}


def detect_image(data: bytes) -> str | None:
    """Desteklenen bir resimse uzantısını (.jpg, .png, .webp), değilse None döndürür."""
    for magic, ext in _SIGNATURES.items():
        if data.startswith(magic):
            return ext
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None
