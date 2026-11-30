from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks

from api.config.messages import TEXTS
from api.routers.deps import CtxDep, UserDep
from api.schemas.accounts import (
    AccountDelete,
    AddressIn,
    AddressOut,
    CodeConfirmIn,
    CodeSendIn,
    CodeSendOut,
    ForgotOut,
    IdentityIn,
    LoginIn,
    MeOut,
    PasswordChange,
    PasswordForgot,
    PasswordReset,
    ProfileUpdate,
    RegisterIn,
    TokenOut,
)
from api.schemas.common import Channel
from api.services import accounts, addresses, identity, verification

router = APIRouter()


@router.post("/auth/register", response_model=TokenOut, status_code=201, tags=["auth"])
def register(data: RegisterIn, ctx: CtxDep):
    return accounts.register(ctx, data)


@router.post("/auth/login", response_model=TokenOut, tags=["auth"])
def login(data: LoginIn, ctx: CtxDep):
    return accounts.login(ctx, data.email, data.password)


@router.get("/auth/me", response_model=MeOut, tags=["auth"])
def me(ctx: CtxDep, user: UserDep):
    return accounts.me(ctx, user["id"])


@router.patch("/auth/me", response_model=MeOut, tags=["auth"])
def update_me(data: ProfileUpdate, ctx: CtxDep, user: UserDep):
    return accounts.update_profile(ctx, user, data)


@router.post("/auth/me/delete", status_code=204, tags=["auth"])
def delete_me(data: AccountDelete, ctx: CtxDep, user: UserDep) -> None:
    accounts.delete_account(ctx, user, data.password)


@router.post("/auth/password", response_model=TokenOut, tags=["auth"])
def change_password(data: PasswordChange, ctx: CtxDep, user: UserDep):
    """Signs out every other device; the response carries a new token for this one."""
    return accounts.change_password(ctx, user, data)


@router.post("/auth/password/forgot", response_model=ForgotOut, status_code=202, tags=["auth"])
def forgot_password(data: PasswordForgot, ctx: CtxDep, background: BackgroundTasks):
    """Always 202, whether the account exists or not."""
    code = accounts.start_reset(ctx, data.email)
    if code:
        # Sent after the response, so response time does not reveal that a mail is being sent.
        background.add_task(ctx.services.mailer.send, data.email.lower(), TEXTS["code.subject"],
                            verification.code_text(ctx, code))
    return ForgotOut(dev_code=code if ctx.settings.is_local else None)


@router.post("/auth/password/reset", status_code=204, tags=["auth"])
def reset_password(data: PasswordReset, ctx: CtxDep) -> None:
    accounts.finish_reset(ctx, data)


@router.post("/verify/{channel}/send", response_model=CodeSendOut, tags=["verification"])
def send_code(channel: Channel, ctx: CtxDep, user: UserDep, data: CodeSendIn | None = None):
    return verification.send(ctx, user, channel, data.email if data else None)


@router.post("/verify/{channel}/confirm", response_model=MeOut, tags=["verification"])
def confirm_code(channel: Channel, data: CodeConfirmIn, ctx: CtxDep, user: UserDep):
    return verification.confirm(ctx, user, channel, data.code)


@router.post("/identity", response_model=MeOut, tags=["verification"])
def submit_identity(data: IdentityIn, ctx: CtxDep, user: UserDep):
    identity.submit(ctx, user, data)
    return accounts.me(ctx, user["id"])


@router.get("/addresses", response_model=list[AddressOut], tags=["addresses"])
def list_addresses(ctx: CtxDep, user: UserDep):
    return addresses.for_user(ctx, user)


@router.post("/addresses", response_model=AddressOut, status_code=201, tags=["addresses"])
def create_address(data: AddressIn, ctx: CtxDep, user: UserDep):
    return addresses.save(ctx, user, data)


@router.put("/addresses/{address_id}", response_model=AddressOut, tags=["addresses"])
def update_address(address_id: int, data: AddressIn, ctx: CtxDep, user: UserDep):
    return addresses.save(ctx, user, data, address_id)


@router.delete("/addresses/{address_id}", status_code=204, tags=["addresses"])
def delete_address(address_id: int, ctx: CtxDep, user: UserDep) -> None:
    addresses.delete(ctx, user, address_id)
