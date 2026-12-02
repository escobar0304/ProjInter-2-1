"""Palavras-passe guardadas só como hash Argon2id (RNF23, ADR-0003)."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """True se o hash foi criado com parâmetros antigos e deve ser recalculado no login."""
    return _hasher.check_needs_rehash(password_hash)
