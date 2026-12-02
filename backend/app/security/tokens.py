"""Tokens dos links enviados por email: o link leva o token, a base de dados guarda o hash."""

import hashlib
import secrets


def generate_token() -> tuple[str, str]:
    """Devolve (token, hash). O token vai no email; só o hash fica na base de dados."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
