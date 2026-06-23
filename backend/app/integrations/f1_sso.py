from dataclasses import dataclass

import httpx
from jose import jwt

from app.core.config import settings

_jwks_cache: dict | None = None


@dataclass
class KeycloakUser:
    sub: str
    preferred_username: str
    roles: set[str]


async def _get_jwks() -> dict:
    global _jwks_cache
    if _jwks_cache is None:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{settings.keycloak_issuer}/protocol/openid-connect/certs"
            )
            resp.raise_for_status()
            _jwks_cache = resp.json()
    return _jwks_cache


async def verify_token(token: str) -> KeycloakUser:
    jwks = await _get_jwks()
    try:
        claims = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            audience=settings.keycloak_audience,
            issuer=settings.keycloak_issuer,
        )
    except jwt.JWTError as exc:
        raise ValueError("Invalid or expired token") from exc

    realm_roles = set(claims.get("realm_access", {}).get("roles", []))
    return KeycloakUser(
        sub=claims["sub"],
        preferred_username=claims.get("preferred_username", ""),
        roles=realm_roles,
    )
