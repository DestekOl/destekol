"""Connection, authentication and authorization dependencies reused by every router."""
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

_bearer = HTTPBearer(auto_error=False)


def get_ctx(request: Request) -> Iterator[Ctx]:
    services = request.app.state.services
    conn = connect(services.settings.database_path)
    try:
        yield Ctx(conn=conn, services=services, ip=request.client.host if request.client else None)
    finally:
        conn.close()


CtxDep = Annotated[Ctx, Depends(get_ctx)]


def optional_user(ctx: CtxDep,
                  credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> dict | None:
    if credentials is None:
        return None
    claims = decode_access_token(ctx.settings.secret_key, credentials.credentials)
    user = users_repo.get(ctx.conn, int(claims["sub"]))
    if user is None or user["status"] == "DELETED":
        raise AppError("auth.invalid_token", 401)
    # A JWT cannot be revoked by itself, so status and token version are re-checked on every request.
    if user["status"] == "SUSPENDED":
        raise AppError("auth.account_suspended", 403)
    if user["token_version"] != claims["ver"]:
        raise AppError("auth.invalid_token", 401)
    return user


ViewerDep = Annotated[dict | None, Depends(optional_user)]


def current_user(user: ViewerDep) -> dict:
    if user is None:
        raise AppError("auth.missing_token", 401)
    return user


UserDep = Annotated[dict, Depends(current_user)]


def verified_user(ctx: CtxDep, user: UserDep) -> dict:
    """Posting and requesting need the verifications listed in settings.required_verifications."""
    if missing_verifications(user, ctx.settings):
        raise AppError("verify.required", 403)
    return user


def require_admin(user: UserDep) -> dict:
    if user["role"] != "ADMIN":
        raise AppError("auth.forbidden", 403)
    return user


VerifiedDep = Annotated[dict, Depends(verified_user)]
AdminDep = Annotated[dict, Depends(require_admin)]
