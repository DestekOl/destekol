"""Bağımlılıklar: veritabanı bağlantısı, kimlik doğrulama ve yetkilendirme. Bütün router'larda yeniden kullanılır.

Katman: router yardımcısı. FastAPI "Depends" ile bunları istek başına çalıştırır. Zincir şöyledir: CtxDep (bağlantı) ->
ViewerDep (anahtar varsa kullanıcı, yoksa None) -> UserDep (giriş şart) -> VerifiedDep (doğrulamalar tamam) veya AdminDep (yönetici).
"""
from __future__ import annotations

from typing import Annotated, Iterator

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.core.context import Ctx
from api.core.database import connect
from api.core.errors import AppError
from api.core.security import decode_access_token
from api.repositories import users as users_repo
from api.schemas.accounts import missing_verifications

# Authorization: Bearer <anahtar> başlığını okur. auto_error=False: anahtar yoksa kendi hatamızı (Türkçe mesajlı) veririz.
_bearer = HTTPBearer(auto_error=False)


def get_ctx(request: Request) -> Iterator[Ctx]:
    """İstek için bağlantı açar ve istek bitince (hata olsa bile) kapatır. IP adresi denetim kaydı ve hız sınırı içindir."""
    services = request.app.state.services
    conn = connect(services.settings.database_path)
    try:
        yield Ctx(conn=conn, services=services, ip=request.client.host if request.client else None)
    finally:
        conn.close()


# Router fonksiyonlarına "ctx: CtxDep" yazmak yeterlidir.
CtxDep = Annotated[Ctx, Depends(get_ctx)]


def optional_user(ctx: CtxDep,
                  credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> dict | None:
    """Anahtar varsa kullanıcıyı döndürür, yoksa None. Herkese açık ama girişliye farklı davranan uç noktalar (ilan detayı) için."""
    if credentials is None:
        return None
    claims = decode_access_token(ctx.settings.secret_key, credentials.credentials)
    user = users_repo.get(ctx.conn, int(claims["sub"]))
    if user is None or user["status"] == "DELETED":
        raise AppError("auth.invalid_token", 401)
    # JWT kendi başına iptal edilemez. Bu yüzden hesap durumu ve token_version her istekte veritabanından yeniden denetlenir.
    if user["status"] == "SUSPENDED":
        raise AppError("auth.account_suspended", 403)
    if user["token_version"] != claims["ver"]:
        raise AppError("auth.invalid_token", 401)
    return user


# Girişsiz de çağrılabilen uç noktalar için (kullanıcı veya None).
ViewerDep = Annotated[dict | None, Depends(optional_user)]


def current_user(user: ViewerDep) -> dict:
    """Giriş zorunlu: anahtar yoksa 401."""
    if user is None:
        raise AppError("auth.missing_token", 401)
    return user


# Giriş gerektiren uç noktalar için.
UserDep = Annotated[dict, Depends(current_user)]


def verified_user(ctx: CtxDep, user: UserDep) -> dict:
    """İlan açmak ve talep göndermek, ayarlardaki zorunlu doğrulamaları (varsayılan e-posta ve telefon) ister, yoksa 403."""
    if missing_verifications(user, ctx.settings):
        raise AppError("verify.required", 403)
    return user


def require_admin(user: UserDep) -> dict:
    """Yalnız yönetici rolü geçer, diğerleri 403 alır."""
    if user["role"] != "ADMIN":
        raise AppError("auth.forbidden", 403)
    return user


# Doğrulamaları tamam kullanıcı gerektirenler ve yönetici gerektirenler için.
VerifiedDep = Annotated[dict, Depends(verified_user)]
AdminDep = Annotated[dict, Depends(require_admin)]
