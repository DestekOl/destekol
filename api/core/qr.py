"""QR kod üretimi ve çözümü. Kütüphane değişirse iş kurallarına dokunulmasın diye ayrı tutulur.

Katman: çekirdek. Teslim sırasında alıcı QR kodu gösterir, veren okutur; kodun içeriği handovers.token değeridir.
Kullanan: api/services/handover.py.
"""
from __future__ import annotations

import io

import qrcode
import qrcode.image.svg
from qrcode.constants import ERROR_CORRECT_M

# Önek, tarayıcının uygulamaya ait olmayan QR kodlarını (ör. başka bir uygulamanın kodu) baştan reddetmesini sağlar.
QR_PREFIX = "DESTEKOL:"


def qr_payload(token: str) -> str:
    """Teslim anahtarını QR içine yazılacak metne çevirir."""
    return f"{QR_PREFIX}{token}"


def parse_payload(code: str) -> str:
    """QR'dan okunan metinden anahtarı ayıklar. Önek yoksa metni olduğu gibi döndürür (elle yazılmış kod için)."""
    code = code.strip()
    return code[len(QR_PREFIX):] if code.startswith(QR_PREFIX) else code


def render_svg(payload: str) -> str:
    """QR kodu SVG metni olarak çizer. M düzeyi hata düzeltme, kodun biraz kirlenmesine veya kırışmasına dayanıklıdır."""
    image = qrcode.make(payload, image_factory=qrcode.image.svg.SvgPathImage,
                        error_correction=ERROR_CORRECT_M, box_size=10, border=2)
    buffer = io.BytesIO()
    image.save(buffer)
    return buffer.getvalue().decode("utf-8")
