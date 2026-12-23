import hmac

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.core.errors import ServiceError

bearer = HTTPBearer(auto_error=False)


def require_service(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    settings: Settings = Depends(get_settings),
) -> None:
    """Only the Django backend, which holds the shared token, may call protected routes."""
    expected = settings.service_token.get_secret_value().encode()
    if credentials is None or not hmac.compare_digest(credentials.credentials.encode(), expected):
        raise ServiceError(401, "unauthorized", "Service authentication failed.")
