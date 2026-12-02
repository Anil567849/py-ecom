"""Password hashing + JWT helpers (like bcrypt + jsonwebtoken in Node). No DB, no HTTP here."""

from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

# argon2id: the current recommended password hash (stronger than bcrypt against GPU attacks)
password_hash = PasswordHash.recommended()

# Used to spend the same time verifying when the email doesn't exist,
# so response time doesn't reveal which emails are registered.
DUMMY_HASH = password_hash.hash("dummy-password-for-timing")


def hash_password(plain: str) -> str:
    return password_hash.hash(plain)  # salt is generated and stored inside the hash string


def verify_password(plain: str, hashed: str) -> bool:
    return password_hash.verify(plain, hashed)


def create_access_token(subject: str | int, extra: dict | None = None) -> str:
    """jwt.sign({ sub, ...extra }, secret, { expiresIn })"""
    now = datetime.now(UTC)
    payload = {
        "sub": str(subject),  # "subject" = who the token is about (user id). Must be a string.
        "iat": now,  # issued at
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),  # PyJWT checks it
        **(extra or {}),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """jwt.verify(). Raises jwt.InvalidTokenError (bad signature, expired, malformed...)."""
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],  # never let the token choose its own algorithm
        options={"require": ["sub", "exp"]},
    )
