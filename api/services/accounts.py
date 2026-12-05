"""Hesap servisi: kayıt, giriş, profil, parola ve hesap kapatma.

Katman: servis (iş kuralları). Güvenlik kararları: giriş hatası mesajı e-posta var mı yok mu ayırt ettirmez, yanlış girişler
sınırlanır, parola değişince eski oturumlar geçersiz olur, hesap kapatmada kişisel veri silinir ama biten teslimler anonim kalır.
"""
from __future__ import annotations

from api.config.messages import TEXTS
from api.core.clock import now_text
from api.core.context import Ctx
from api.core.database import transaction
from api.core.errors import AppError
from api.core.phone import normalize_tr_mobile
from api.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from api.repositories import addresses as addresses_repo
from api.repositories import codes as codes_repo
from api.repositories import notifications as notifications_repo
from api.repositories import users as repo
from api.repositories import verifications as verifications_repo
from api.schemas.accounts import MeOut, PasswordChange, PasswordReset, ProfileUpdate, RegisterIn, TokenOut
from api.services import audit, moderation, photos, requests, verification
from api.services.notifications import notify

# Parola sıfırlama kodları verification_codes tablosunda bu kanalla tutulur.
RESET_CHANNEL = "reset"


def me(ctx: Ctx, user_id: int) -> MeOut:
    """Kişinin kendi hesap bilgisi."""
    return MeOut.build(repo.get(ctx.conn, user_id), ctx.settings)


def _token(ctx: Ctx, user_id: int) -> TokenOut:
    """Kişi için oturum anahtarı üretir ve güncel hesap bilgisiyle birlikte döndürür."""
    user = repo.get(ctx.conn, user_id)
    token = create_access_token(ctx.settings.secret_key, user, ctx.settings.token_ttl_minutes)
    return TokenOut(access_token=token, user=MeOut.build(user, ctx.settings))


def _phone(raw: str) -> str:
    """Telefonu +905... biçimine çevirir, geçersizse 422."""
    phone = normalize_tr_mobile(raw)
    if phone is None:
        raise AppError("phone.invalid", 422)
    return phone


def register(ctx: Ctx, data: RegisterIn) -> TokenOut:
    """Yeni hesap açar. KVKK onayı şarttır. E-posta ve telefon tekrarını veritabanı UNIQUE kısıtı yakalar. Kayıttan sonra doğrudan giriş yapılmış olur."""
    if not data.kvkk_consent:
        raise AppError("auth.kvkk_required", 422)
    is_organization = data.account_type == "ORGANIZATION"
    if is_organization and not data.organization_name:
        raise AppError("auth.organization_name_required", 422)
    with transaction(ctx.conn):
        user_id = repo.create(
            ctx.conn, account_type=data.account_type,
            organization_name=data.organization_name if is_organization else None,
            first_name=data.first_name, last_name=data.last_name, email=data.email.lower(), phone=_phone(data.phone),
            password_hash=hash_password(data.password), kvkk_accepted_at=now_text())
        notify(ctx, user_id, "user.welcome", ("verify", user_id))
        audit.record(ctx, user_id, "user.registered", account_type=data.account_type)
    return _token(ctx, user_id)


def login(ctx: Ctx, email: str, password: str) -> TokenOut:
    """E-posta ve parolayla giriş. Başarısız denemeler (e-posta ve IP) bazında sınırlanır."""
    email = email.lower()
    limiter, key = ctx.services.login_limiter, f"{email}|{ctx.ip}"
    wait = limiter.retry_after(key)
    if wait:
        raise AppError("auth.locked", 429, seconds=wait)
    user = repo.by_email(ctx.conn, email)
    valid = verify_password(password, user["password_hash"] if user else DUMMY_HASH)
    # "Böyle kullanıcı yok" ile "parola yanlış" aynı hatayı verir: cevap hangi e-postaların kayıtlı olduğunu ele vermemeli.
    # Kullanıcı yoksa da sahte özetle karşılaştırma yapıldığı için cevap süresi de aynıdır.
    if user is None or not valid:
        limiter.record_failure(key)
        raise AppError("auth.bad_credentials", 401)
    if user["status"] == "SUSPENDED":
        raise AppError("auth.account_suspended", 403)
    limiter.reset(key)
    audit.record(ctx, user["id"], "user.logged_in")
    return _token(ctx, user["id"])


def update_profile(ctx: Ctx, user: dict, data: ProfileUpdate) -> MeOut:
    """Profili günceller. Telefon veya e-posta değişirse doğrulama sıfırlanır, e-posta değişimi için mevcut parola gerekir."""
    values = {k: v for k, v in (("first_name", data.first_name), ("last_name", data.last_name)) if v is not None}
    # Yeni telefon veya e-posta yeniden kanıtlanmalıdır: eski doğrulamayı trg_users_contact_changed siler.
    if data.phone is not None and _phone(data.phone) != user["phone"]:
        values["phone"] = _phone(data.phone)
    if data.email is not None and data.email.lower() != user["email"]:
        if not data.current_password:
            raise AppError("auth.current_password_required", 422)
        if not verify_password(data.current_password, user["password_hash"]):
            raise AppError("auth.bad_current_password", 400)
        values["email"] = data.email.lower()
    with transaction(ctx.conn):
        repo.update(ctx.conn, user["id"], **values)
        audit.record(ctx, user["id"], "user.profile_updated", fields=sorted(values))
    return me(ctx, user["id"])


# Profil resimlerinin upload_dir altındaki alt klasörü.
AVATAR_FOLDER = "avatars"


def set_avatar(ctx: Ctx, user: dict, data: bytes) -> MeOut:
    """Profil resmini doğrular (ilan fotoğrafıyla aynı kurallar) ve kaydeder. Önceki resim dosyası silinir."""
    with transaction(ctx.conn):
        path = photos.store(ctx, AVATAR_FOLDER, user["id"], data)
        repo.update(ctx.conn, user["id"], avatar_path=path)
        audit.record(ctx, user["id"], "user.avatar_changed")
    # Eski dosya işlem kaydedildikten sonra silinir: işlem geri alınırsa elde resim kalmaya devam eder.
    if user["avatar_path"]:
        photos.delete_files(ctx, [user["avatar_path"]])
    return me(ctx, user["id"])


def remove_avatar(ctx: Ctx, user: dict) -> MeOut:
    """Profil resmini kaldırır ve dosyasını siler. Resmi olmayan kişi için de hata vermez (silme tekrarlanabilir)."""
    if user["avatar_path"]:
        with transaction(ctx.conn):
            repo.update(ctx.conn, user["id"], avatar_path=None)
            audit.record(ctx, user["id"], "user.avatar_removed")
        photos.delete_files(ctx, [user["avatar_path"]])
    return me(ctx, user["id"])


def _set_password(ctx: Ctx, user_id: int, password: str, action: str) -> None:
    """Parolayı değiştirir, eski oturumları iptal eder ve denetim kaydı yazar."""
    with transaction(ctx.conn):
        repo.update(ctx.conn, user_id, password_hash=hash_password(password))
        # Eski parolayla açık duran bütün oturumlar kapatılır (parola çalındıysa saldırgan da dışarıda kalır).
        repo.revoke_tokens(ctx.conn, user_id)
        audit.record(ctx, user_id, action)


def change_password(ctx: Ctx, user: dict, data: PasswordChange) -> TokenOut:
    """Mevcut parolayı doğrulayıp yenisini koyar. Eski oturumlar kapandığı için yeni bir anahtar döndürülür."""
    if not verify_password(data.current_password, user["password_hash"]):
        raise AppError("auth.bad_current_password", 400)
    _set_password(ctx, user["id"], data.new_password, "user.password_changed")
    return _token(ctx, user["id"])


def start_reset(ctx: Ctx, email: str) -> str | None:
    """Postalanacak kodu döndürür, uygun hesap yoksa None. Çağıran iki durumda da aynı cevabı verir (hesap varlığı sızmaz)."""
    user = repo.by_email(ctx.conn, email.lower())
    if user is None or user["status"] != "ACTIVE" or verification.seconds_until_resend(ctx, user["id"], RESET_CHANNEL):
        return None
    code, _ = verification.issue(ctx, user["id"], RESET_CHANNEL, user["email"])
    return code


def finish_reset(ctx: Ctx, data: PasswordReset) -> None:
    """Koddan yeni parola belirler."""
    user = repo.by_email(ctx.conn, data.email.lower())
    if user is None:
        raise AppError("verify.no_active_code", 400)
    try:
        record = verification.redeem(ctx, user["id"], RESET_CHANNEL, data.code)
    except AppError as exc:
        # Her hata için tek cevap: mesaj farklı olsaydı hesabın var olup olmadığı anlaşılırdı.
        raise AppError("verify.no_active_code", 400) from exc
    if record["target"] != user["email"]:
        raise AppError("verify.no_active_code", 400)
    _set_password(ctx, user["id"], data.new_password, "user.password_reset")


def leave_platform(ctx: Ctx, user_id: int, actor_id: int, reason_key: str) -> None:
    """Askıya alınan veya silinen hesabın bütün açık işlerini sonlandırır (ilanlar kaldırılır, talepler iptal olur). Çağıranın işlemi içinde çalışır."""
    moderation.remove_all_of_user(ctx, user_id, actor_id, TEXTS[reason_key])
    requests.end_all_of_requester(ctx, user_id, actor_id)


def delete_account(ctx: Ctx, user: dict, password: str) -> None:
    """KVKK silme hakkı: kişisel veri silinir, tamamlanmış teslimler anonim bir adla (“Silinmiş Kullanıcı”) kalır.

    Satır silinmez, anonimleştirilir: geçmiş talepler, puanlar ve istatistikler başka kişilerin kayıtlarıdır, bozulmamalı."""
    if user["role"] == "ADMIN":
        raise AppError("account.admin_cannot_delete", 409)
    if not verify_password(password, user["password_hash"]):
        raise AppError("auth.bad_current_password", 400)
    user_id = user["id"]
    with transaction(ctx.conn):
        leave_platform(ctx, user_id, user_id, "listing.removed_deleted")
        photo_paths = photos.detach_all(ctx, user_id)
        if user["avatar_path"]:
            photo_paths.append(user["avatar_path"])
        addresses_repo.delete_all(ctx.conn, user_id)
        codes_repo.delete_for_user(ctx.conn, user_id)
        verifications_repo.delete_for_user(ctx.conn, user_id)
        notifications_repo.delete_all(ctx.conn, user_id)
        repo.revoke_tokens(ctx.conn, user_id)
        repo.update(
            ctx.conn, user_id, account_type="INDIVIDUAL", organization_name=None,
            first_name=TEXTS["account.deleted_first_name"], last_name=TEXTS["account.deleted_last_name"],
            email=f"deleted-{user_id}@deleted.invalid", phone=None, password_hash="deleted", status="DELETED",
            avatar_path=None)
        audit.record(ctx, user_id, "user.deleted")
    # Dosyalar işlem kaydedildikten sonra silinir: işlem geri alınırsa fotoğraflar kaybolmasın.
    photos.delete_files(ctx, photo_paths)
