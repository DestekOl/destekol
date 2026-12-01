"""Güvenlik yardımcıları: parola özeti, HMAC özeti, oturum anahtarı (JWT) ve rastgele kod üretimi.

Katman: çekirdek. Parolalar scrypt ile özetlenir (kasıtlı yavaş ve bellek isteyen bir algoritma: çalınan özetin
kaba kuvvetle çözülmesi pahalıdır). Oturum anahtarı HS256 imzalı JWT'dir. Kullanan: services/accounts, identity,
verification ve routers/deps.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import timedelta
from typing import Any

import jwt

from api.core.clock import utcnow
from api.core.errors import AppError

# scrypt maliyet parametreleri: n işlemci/bellek maliyeti, r blok boyu, p paralellik, dklen çıktı uzunluğu (bayt).
_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}
_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Parolayı rastgele tuzla özetler. Çıktı: scrypt$tuz$özet. Tuz, aynı parolaların aynı özeti vermesini engeller."""
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


# E-posta bilinmiyorsa bu özetle karşılaştırılır: olmayan hesap da yanlış parola kadar uzun sürer, böylece
# cevap süresinden "bu e-posta kayıtlı mı" bilgisi sızmaz (zamanlama saldırısı).
DUMMY_HASH = hash_password(secrets.token_hex(8))


def verify_password(password: str, stored: str) -> bool:
    """Girilen parolayı saklanan özetle karşılaştırır. compare_digest, süre farkından ipucu vermez."""
    parts = stored.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(parts[1]), **_SCRYPT)
    return hmac.compare_digest(digest.hex(), parts[2])


def keyed_hash(secret: str, value: str) -> str:
    """Anahtarlı ve deterministik HMAC özeti. Değeri (T.C. numarası, tek kullanımlık kod) saklamadan karşılaştırmayı
    veya tekilleştirmeyi sağlar: aynı girdi hep aynı özeti verir, anahtarsız kimse özeti hesaplayamaz."""
    return hmac.new(secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def create_access_token(secret: str, user: dict, ttl_minutes: int) -> str:
    """Oturum anahtarı (JWT) üretir. sub: kullanıcı, ver: token_version (iptal için), iat/exp: veriliş ve bitiş."""
    now = utcnow()
    claims = {"sub": str(user["id"]), "ver": user["token_version"], "iat": now,
              "exp": now + timedelta(minutes=ttl_minutes)}
    return jwt.encode(claims, secret, algorithm=_ALGORITHM)


def decode_access_token(secret: str, token: str) -> dict[str, Any]:
    """Anahtarı doğrular ve içeriğini döndürür. İmza bozuk, süre dolmuş veya alan eksikse 401 hatası verir."""
    try:
        return jwt.decode(token, secret, algorithms=[_ALGORITHM], options={"require": ["sub", "ver", "exp"]})
    except jwt.PyJWTError as exc:
        raise AppError("auth.invalid_token", 401) from exc


def random_digits(length: int) -> str:
    """Sayısal tek kullanımlık kod. `secrets` tahmin edilemez, `random` modülü ise tahmin edilebilir."""
    return "".join(secrets.choice("0123456789") for _ in range(length))


def random_token() -> str:
    """Teslim QR'ı gibi tahmin edilemez uzun bir anahtar üretir (24 bayt, URL'de güvenle taşınır)."""
    return secrets.token_urlsafe(24)


def same_secret(a: str, b: str) -> bool:
    """İki gizli metni sabit sürede karşılaştırır (karakter karakter erken çıkış yapan == kullanılmaz)."""
    return hmac.compare_digest(a.encode(), b.encode())
