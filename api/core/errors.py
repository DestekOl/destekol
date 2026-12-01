"""İş hatası türü ve HTTP hata yakalayıcısı.

Katman: çekirdek. Servisler HTTP bilmez, yalnız AppError fırlatır. Yakalayıcı bunu {"detail": ..., "code": ...}
biçiminde JSON'a çevirir. Böylece mesaj metinleri tek yerde (api/config/messages.py) durur.
"""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from api.config.messages import ERRORS


class AppError(Exception):
    """İş kuralı hatası. `key`, api.config.messages.ERRORS içindeki mesajı seçer. Servis HTTP cevabı kurmaz."""

    def __init__(self, key: str, status: int = 400, **params) -> None:
        """Hata anahtarını, HTTP durum kodunu ve mesaj yer tutucu değerlerini saklar."""
        self.key = key
        self.status = status
        self.params = params
        super().__init__(key)

    @property
    def message(self) -> str:
        """Kullanıcıya gösterilecek Türkçe mesaj. {days} gibi yer tutucular params ile doldurulur."""
        return ERRORS[self.key].format(**self.params)


def install_error_handlers(app: FastAPI) -> None:
    """AppError'ı yakalayıp JSON cevaba çeviren yakalayıcıyı uygulamaya ekler."""
    @app.exception_handler(AppError)
    async def _handle(_: Request, exc: AppError) -> JSONResponse:
        """AppError'ı {detail: mesaj, code: anahtar} biçimli JSON cevaba çevirir."""
        # code alanı istemcinin hata türünü metne bakmadan anlaması içindir (ör. çeviri veya ekran yönlendirme).
        return JSONResponse({"detail": exc.message, "code": exc.key}, status_code=exc.status)
