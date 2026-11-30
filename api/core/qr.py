"""QR rendering, kept apart so the library can change without touching business rules."""
from __future__ import annotations

import io

import qrcode
import qrcode.image.svg
from qrcode.constants import ERROR_CORRECT_M

# The prefix lets the scanner reject QR codes that do not belong to the app.
QR_PREFIX = "DESTEKOL:"


def qr_payload(token: str) -> str:
    return f"{QR_PREFIX}{token}"


def parse_payload(code: str) -> str:
    code = code.strip()
    return code[len(QR_PREFIX):] if code.startswith(QR_PREFIX) else code


def render_svg(payload: str) -> str:
    image = qrcode.make(payload, image_factory=qrcode.image.svg.SvgPathImage,
                        error_correction=ERROR_CORRECT_M, box_size=10, border=2)
    buffer = io.BytesIO()
    image.save(buffer)
    return buffer.getvalue().decode("utf-8")
