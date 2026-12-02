import os

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

load_dotenv()

PUBLIC_KEYCLOAK_URL = os.environ["KEYCLOAK_URL"].rstrip("/")

INTERNAL_KEYCLOAK_URL = os.getenv(
    "KEYCLOAK_INTERNAL_URL",
    PUBLIC_KEYCLOAK_URL
).rstrip("/")

KEYCLOAK_REALM = os.environ["KEYCLOAK_REALM"]

ISSUER = f"{PUBLIC_KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}"
AUDIENCE = "innovatech-hr-api"
CLIENT_ID = "innovatech-hr-portal"

jwks = PyJWKClient(
    f"{INTERNAL_KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certs"
)

bearer = HTTPBearer(auto_error=False)


def require_authenticated(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    try:
        signing_key = jwks.get_signing_key_from_jwt(
            credentials.credentials
        )

        claims = jwt.decode(
            credentials.credentials,
            signing_key.key,
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=AUDIENCE
        )

    except jwt.PyJWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid access token"
        )

    if claims.get("azp") != CLIENT_ID:
        raise HTTPException(
            status_code=401,
            detail="Invalid token client"
        )

    return claims


def require_hr(claims: dict = Depends(require_authenticated)):
    roles = claims.get("realm_access", {}).get("roles", [])

    if "hr-manager" not in roles:
        raise HTTPException(
            status_code=403,
            detail="HR permission required"
        )

    return claims


def require_employee(claims: dict = Depends(require_authenticated)):
    username = claims.get("preferred_username")

    if not isinstance(username, str) or not username.strip():
        raise HTTPException(
            status_code=403,
            detail="Employee identity missing"
        )

    return claims