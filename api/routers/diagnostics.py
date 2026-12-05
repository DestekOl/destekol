"""İstemci hata raporu uç noktası: uygulamanın yakaladığı hataları sunucu günlüğüne düşürür (sorun teşhisi için).

Katman: router. Giriş gerekmez (giriş sayfası açılmadan da hata olabilir); geçerli anahtar varsa kullanıcı no eklenir,
geçersiz anahtar raporu engellemez. Kötüye kullanıma karşı gövde ve alan boyutu sınırlıdır, adres başına sayı sınırlıdır.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.core.clock import now_text
from api.core.errors import AppError
from api.core.logs import log_client_error
from api.routers.deps import CtxDep, optional_user
from api.schemas.diagnostics import ClientErrorIn

router = APIRouter(tags=["system"])
_bearer = HTTPBearer(auto_error=False)


def reporter(ctx: CtxDep, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> dict | None:
    """Raporu gönderen kullanıcı; anahtar yoksa veya geçersizse None (rapor yine de kabul edilir)."""
    try:
        return optional_user(ctx, credentials)
    except AppError:
        return None


@router.post("/client-errors", status_code=204)
def client_error(body: ClientErrorIn, ctx: CtxDep, user: Annotated[dict | None, Depends(reporter)]) -> Response:
    """İstemci hatasını client-errors.log'a yazar. Adres başına pencere içinde sınırlıdır (aşılırsa 429)."""
    limiter, key = ctx.services.client_error_limiter, ctx.ip or "-"
    wait = limiter.retry_after(key)
    if wait:
        raise AppError("report.rate_limited", 429, seconds=wait)
    limiter.record_failure(key)
    record = {"at": now_text(), "user_id": user["id"] if user else None, "ip": ctx.ip}
    # Metinler tek satıra indirilmez (JSON zaten kaçışlar) ama kontrol karakterleri temizlenmez: yığın izi çok satırlıdır.
    record.update(body.model_dump())
    log_client_error(record)
    return Response(status_code=204)
