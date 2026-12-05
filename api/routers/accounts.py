"""Hesap uç noktaları: kayıt, giriş, profil, parola, doğrulama kodları, kimlik başvurusu ve adresler.

Katman: router. Yalnız HTTP ile ilgilenir: gelen veriyi şemayla doğrular, ilgili servisi çağırır, sonucu döndürür.
İş kuralı burada yazılmaz, services/ klasöründedir. Buradaki fonksiyon açıklamaları /docs sayfasında ve
docs/openapi.json içinde uç nokta açıklaması olarak görünür.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, UploadFile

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

# Bütün yollar /api/v1 önekiyle main.py içinde bağlanır.
router = APIRouter()


@router.post("/auth/register", response_model=TokenOut, status_code=201, tags=["auth"])
def register(data: RegisterIn, ctx: CtxDep):
    """Yeni hesap açar ve giriş yapılmış halde oturum anahtarını döndürür. KVKK onayı zorunludur."""
    return accounts.register(ctx, data)


@router.post("/auth/login", response_model=TokenOut, tags=["auth"])
def login(data: LoginIn, ctx: CtxDep):
    """E-posta ve parolayla giriş yapar. Çok sayıda hatalı denemeden sonra geçici olarak kilitlenir (429)."""
    return accounts.login(ctx, data.email, data.password)


@router.get("/auth/me", response_model=MeOut, tags=["auth"])
def me(ctx: CtxDep, user: UserDep):
    """Giriş yapan kişinin hesap bilgisi ve eksik doğrulamaları."""
    return accounts.me(ctx, user["id"])


@router.patch("/auth/me", response_model=MeOut, tags=["auth"])
def update_me(data: ProfileUpdate, ctx: CtxDep, user: UserDep):
    """Ad, soyad, telefon veya e-postayı günceller. Telefon veya e-posta değişirse yeniden doğrulama gerekir."""
    return accounts.update_profile(ctx, user, data)


@router.post("/auth/me/avatar", response_model=MeOut, tags=["auth"])
def upload_avatar(ctx: CtxDep, user: UserDep, avatar: Annotated[UploadFile, File()]):
    """Profil resmi yükler veya değiştirir (JPG, PNG veya WEBP, boyut sınırlı). Eski resim silinir."""
    # Sınırın bir bayt fazlası okunur: büyük dosya, tamamı belleğe alınmadan reddedilir.
    data = avatar.file.read(ctx.settings.max_upload_bytes + 1)
    return accounts.set_avatar(ctx, user, data)


@router.delete("/auth/me/avatar", response_model=MeOut, tags=["auth"])
def delete_avatar(ctx: CtxDep, user: UserDep):
    """Profil resmini kaldırır. Resmi yoksa da başarılı döner."""
    return accounts.remove_avatar(ctx, user)


@router.post("/auth/me/delete", status_code=204, tags=["auth"])
def delete_me(data: AccountDelete, ctx: CtxDep, user: UserDep) -> None:
    """Hesabı kapatır (KVKK silme hakkı): kişisel veri silinir, ilanlar kaldırılır, talepler iptal edilir. Parola ister."""
    accounts.delete_account(ctx, user, data.password)


@router.post("/auth/password", response_model=TokenOut, tags=["auth"])
def change_password(data: PasswordChange, ctx: CtxDep, user: UserDep):
    """Parolayı değiştirir. Diğer bütün cihazlardaki oturumlar kapanır, cevap bu cihaz için yeni bir anahtar taşır."""
    return accounts.change_password(ctx, user, data)


@router.post("/auth/password/forgot", response_model=ForgotOut, status_code=202, tags=["auth"])
def forgot_password(data: PasswordForgot, ctx: CtxDep, background: BackgroundTasks):
    """Parola sıfırlama kodu ister. Hesap var olsun olmasın her zaman 202 döner: cevaptan e-postanın kayıtlı olduğu anlaşılmasın."""
    code = accounts.start_reset(ctx, data.email)
    if code:
        # Cevap döndükten sonra gönderilir: cevap süresi, mail gönderildiğini (yani hesabın var olduğunu) ele vermesin.
        background.add_task(ctx.services.mailer.send, data.email.lower(), TEXTS["code.subject"],
                            verification.code_text(ctx, code))
    return ForgotOut(dev_code=code if ctx.settings.is_local else None)


@router.post("/auth/password/reset", status_code=204, tags=["auth"])
def reset_password(data: PasswordReset, ctx: CtxDep) -> None:
    """E-postadaki kodla yeni parola belirler. Başarılı olunca eski oturumlar kapanır."""
    accounts.finish_reset(ctx, data)


@router.post("/verify/{channel}/send", response_model=CodeSendOut, tags=["verification"])
def send_code(channel: Channel, ctx: CtxDep, user: UserDep, data: CodeSendIn | None = None):
    """Doğrulama kodu gönderir. channel: email, phone veya edu (öğrenci e-postası, gövdede email gerekir)."""
    return verification.send(ctx, user, channel, data.email if data else None)


@router.post("/verify/{channel}/confirm", response_model=MeOut, tags=["verification"])
def confirm_code(channel: Channel, data: CodeConfirmIn, ctx: CtxDep, user: UserDep):
    """Gelen kodu doğrular. Yanlış deneme sayısı sınırlıdır."""
    return verification.confirm(ctx, user, channel, data.code)


@router.post("/identity", response_model=MeOut, tags=["verification"])
def submit_identity(data: IdentityIn, ctx: CtxDep, user: UserDep):
    """T.C. kimlik başvurusu yapar. Numara yalnız özet olarak saklanır, başvuruyu bir yönetici inceler."""
    identity.submit(ctx, user, data)
    return accounts.me(ctx, user["id"])


@router.get("/addresses", response_model=list[AddressOut], tags=["addresses"])
def list_addresses(ctx: CtxDep, user: UserDep):
    """Kişinin kayıtlı adresleri (varsayılan olan en üstte)."""
    return addresses.for_user(ctx, user)


@router.post("/addresses", response_model=AddressOut, status_code=201, tags=["addresses"])
def create_address(data: AddressIn, ctx: CtxDep, user: UserDep):
    """Yeni adres ekler. İlk adres otomatik varsayılan olur."""
    return addresses.save(ctx, user, data)


@router.put("/addresses/{address_id}", response_model=AddressOut, tags=["addresses"])
def update_address(address_id: int, data: AddressIn, ctx: CtxDep, user: UserDep):
    """Adresi günceller (yalnız kendi adresi)."""
    return addresses.save(ctx, user, data, address_id)


@router.delete("/addresses/{address_id}", status_code=204, tags=["addresses"])
def delete_address(address_id: int, ctx: CtxDep, user: UserDep) -> None:
    """Adresi siler. Varsayılan silinirse başka bir adres varsayılan olur."""
    addresses.delete(ctx, user, address_id)
