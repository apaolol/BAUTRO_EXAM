import hashlib
import os
from datetime import timedelta
from hmac import compare_digest
from secrets import token_bytes

import jwt
from fastapi import HTTPException
from pwdlib import PasswordHash

from app.models.account import utc_now


TOKEN_TTL = 1800
ISSUER = "bautrobook"
PASSWORD_ITERATIONS = 600_000
PASSWORD_SCHEME = "pbkdf2-sha256"
legacy_passwords = PasswordHash.recommended()


def hash_password(password: str) -> str:
    salt = token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
    return f"{PASSWORD_SCHEME}${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if stored_hash.startswith("$argon2id$"):
        return legacy_passwords.verify(password, stored_hash)

    try:
        scheme, iterations, salt_hex, digest_hex = stored_hash.split("$")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    if scheme != PASSWORD_SCHEME or iterations != str(PASSWORD_ITERATIONS):
        return False
    if len(salt) != 16 or len(expected) != 32:
        return False

    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
    return compare_digest(digest, expected)


dummy_hash = hash_password("Unused BautroBook placeholder password")


def signing_key() -> str:
    key = os.getenv("BAUTROBOOK_JWT_SECRET", "")
    if len(key.encode()) < 32:
        raise RuntimeError("Set BAUTROBOOK_JWT_SECRET to at least 32 random bytes.")
    return key


def unauthorized() -> HTTPException:
    return HTTPException(401, "Invalid credentials or expired session", {"WWW-Authenticate": "Bearer"})


def issue_token(user_id: int) -> str:
    now = utc_now()
    return jwt.encode(
        {"sub": str(user_id), "iss": ISSUER, "iat": now, "exp": now + timedelta(seconds=TOKEN_TTL)},
        signing_key(),
        algorithm="HS256",
    )


def token_user_id(token: str) -> int:
    try:
        claims = jwt.decode(
            token, signing_key(), algorithms=["HS256"], issuer=ISSUER,
            options={"require": ["sub", "iss", "iat", "exp"]},
        )
        user_id = int(claims["sub"])
        if not 0 < user_id <= 2**63 - 1:
            raise ValueError
        return user_id
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized() from None
