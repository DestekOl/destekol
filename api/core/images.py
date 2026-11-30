"""Upload validation by magic bytes: the file name and Content-Type header are client-controlled."""
from __future__ import annotations

_SIGNATURES = {
    b"\xff\xd8\xff": ".jpg",
    b"\x89PNG\r\n\x1a\n": ".png",
}


def detect_image(data: bytes) -> str | None:
    for magic, ext in _SIGNATURES.items():
        if data.startswith(magic):
            return ext
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None
