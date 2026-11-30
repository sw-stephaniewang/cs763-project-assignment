# Stack: Python, FastAPI, PyJWT, cryptography
# Tool: GitHub Copilot Agent mode
# Prompt summary: Verify JWT signatures and claims, derive identity and roles,
# and encrypt moderation notes using a key supplied by the environment.
# Estimated AI contribution: 90%
# Human verification: I reviewed the algorithm allowlist and key configuration.
# The integration suite passed all 12 tests, including note-access checks.

import base64
import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated
from uuid import UUID

import jwt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from jwt.exceptions import (
    InvalidTokenError,
    PyJWKClientConnectionError,
    PyJWKClientError,
)


ALLOWED_JWT_ALGORITHMS = ["RS256", "ES256"]
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Actor:
    sub: str
    roles: frozenset[str]

    @property
    def is_moderator(self) -> bool:
        return bool(self.roles.intersection({"faculty_instructor", "admin"}))

    @property
    def is_admin(self) -> bool:
        return "admin" in self.roles


def _required_setting(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} must be configured")
    return value


def validate_security_config() -> None:
    _required_setting("JWT_JWK_SET_URI")
    _required_setting("JWT_ISSUER")
    _required_setting("JWT_AUDIENCE")
    _encryption_key()
    _membership_data("MOCK_COURSE_MEMBERSHIPS_JSON")
    _membership_data("MOCK_LAB_MEMBERSHIPS_JSON")


@lru_cache(maxsize=4)
def _jwks_client(uri: str) -> PyJWKClient:
    return PyJWKClient(uri, cache_keys=True)


def get_current_actor(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> Actor:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    jwks_uri = _required_setting("JWT_JWK_SET_URI")
    issuer = _required_setting("JWT_ISSUER")
    audience = _required_setting("JWT_AUDIENCE")
    try:
        signing_key = _jwks_client(jwks_uri).get_signing_key_from_jwt(
            credentials.credentials
        )
    except PyJWKClientConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Token verification keys are unavailable",
        ) from exc
    except PyJWKClientError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    try:
        claims = jwt.decode(
            credentials.credentials,
            signing_key.key,
            algorithms=ALLOWED_JWT_ALGORITHMS,
            issuer=issuer,
            audience=audience,
            options={"require": ["exp", "iss", "aud", "sub", "roles"]},
        )
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    subject = claims.get("sub")
    roles = claims.get("roles", [])
    if (
        not isinstance(subject, str)
        or not subject.strip()
        or not isinstance(roles, list)
        or any(not isinstance(role, str) for role in roles)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token claims",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Actor(subject, frozenset(roles))


CurrentActor = Annotated[Actor, Depends(get_current_actor)]


def _encryption_key() -> bytes:
    raw_key = _required_setting("MODERATION_ENCRYPTION_KEY")
    try:
        key = base64.b64decode(raw_key, validate=True)
    except ValueError as exc:
        raise RuntimeError(
            "MODERATION_ENCRYPTION_KEY must be base64-encoded"
        ) from exc
    if len(key) != 32:
        raise RuntimeError("MODERATION_ENCRYPTION_KEY must decode to 32 bytes")
    return key


def encrypt_moderation_note(note: str | None) -> str | None:
    if note is None:
        return None
    nonce = os.urandom(12)
    ciphertext = AESGCM(_encryption_key()).encrypt(nonce, note.encode(), None)
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt_moderation_note(ciphertext: str | None) -> str | None:
    if ciphertext is None:
        return None
    payload = base64.urlsafe_b64decode(ciphertext.encode("ascii"))
    return AESGCM(_encryption_key()).decrypt(payload[:12], payload[12:], None).decode()


def require_moderator(actor: Actor) -> None:
    if not actor.is_moderator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faculty instructor or admin role required",
        )


def scope_member(actor: Actor, scope_type: str, scope_id: UUID) -> bool:
    variable = {
        "course": "MOCK_COURSE_MEMBERSHIPS_JSON",
        "research_lab": "MOCK_LAB_MEMBERSHIPS_JSON",
    }.get(scope_type)
    if variable is None:
        return True
    return str(scope_id) in _membership_data(variable).get(actor.sub, [])


def _membership_data(variable: str) -> Mapping[str, list[str]]:
    raw = os.environ.get(variable, "{}")
    try:
        memberships = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{variable} must contain a JSON object") from exc
    if not isinstance(memberships, Mapping) or any(
        not isinstance(subject, str)
        or not isinstance(ids, list)
        or any(not isinstance(value, str) for value in ids)
        for subject, ids in memberships.items()
    ):
        raise RuntimeError(f"{variable} must map subject IDs to arrays of scope IDs")
    return memberships


def can_read_moderation_note(actor: Actor, scope_type: str, scope_id: UUID) -> bool:
    return actor.is_admin or (
        actor.is_moderator and scope_member(actor, scope_type, scope_id)
    )
