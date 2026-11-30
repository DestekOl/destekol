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

_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}
_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


# Verified against when the e-mail is unknown, so a missing account takes as long as a wrong password.
DUMMY_HASH = hash_password(secrets.token_hex(8))


def verify_password(password: str, stored: str) -> bool:
    parts = stored.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(parts[1]), **_SCRYPT)
    return hmac.compare_digest(digest.hex(), parts[2])


def keyed_hash(secret: str, value: str) -> str:
    """Deterministic HMAC: compares or de-duplicates a value (T.C. number, one-time code) without storing it."""
    return hmac.new(secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def create_access_token(secret: str, user: dict, ttl_minutes: int) -> str:
    now = utcnow()
    claims = {"sub": str(user["id"]), "ver": user["token_version"], "iat": now,
              "exp": now + timedelta(minutes=ttl_minutes)}
    return jwt.encode(claims, secret, algorithm=_ALGORITHM)


def decode_access_token(secret: str, token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, secret, algorithms=[_ALGORITHM], options={"require": ["sub", "ver", "exp"]})
    except jwt.PyJWTError as exc:
        raise AppError("auth.invalid_token", 401) from exc


def random_digits(length: int) -> str:
    """Numeric one-time code; `secrets` is unpredictable, `random` is not."""
    return "".join(secrets.choice("0123456789") for _ in range(length))


def random_token() -> str:
    return secrets.token_urlsafe(24)


def same_secret(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())
