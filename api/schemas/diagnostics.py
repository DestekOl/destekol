"""İstemci hata raporu şeması: uygulamanın sunucuya bildirdiği hata.

Katman: şema (Pydantic). Her alanın üst sınırı vardır: rapor uç noktası girişsiz açıktır, günlüğü şişirilemesin.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ClientErrorIn(BaseModel):
    """Bir istemci hatası: Flutter hatası, yüklenemeyen resim veya ağ hatası."""

    kind: Literal["flutter_error", "image_load", "network"]
    message: str = Field(max_length=500)
    url: str = Field(default="", max_length=500)
    stack: str = Field(default="", max_length=2000)
    app_version: str = Field(default="", max_length=32)
    platform: str = Field(default="", max_length=40)
    # "standalone" (kurulu uygulama), "browser" vb.
    display_mode: str = Field(default="", max_length=40)
    user_agent: str = Field(default="", max_length=300)
