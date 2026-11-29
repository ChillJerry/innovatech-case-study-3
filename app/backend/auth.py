import os
from pathlib import Path

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

ISSUER = f"{os.environ['KEYCLOAK_URL'].rstrip('/')}/realms/{os.environ['KEYCLOAK_REALM']}"
AUDIENCE = "innovatech-hr-api"
CLIENT_ID = "innovatech-hr-portal"

jwks = PyJWKClient(f"{ISSUER}/protocol/openid-connect/certs")
bearer = HTTPBearer(auto_error=False)


def require_hr(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    try:
        signing_key = jwks.get_signing_key_from_jwt(credentials.credentials)

        claims = jwt.decode(
            credentials.credentials,
            signing_key.key,
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid access token")

    if claims.get("azp") != CLIENT_ID:
        raise HTTPException(status_code=401, detail="Invalid token client")

    roles = claims.get("realm_access", {}).get("roles", [])

    if "hr-manager" not in roles:
        raise HTTPException(status_code=403, detail="HR permission required")

    return claims
