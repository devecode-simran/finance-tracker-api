"""FastAPI dependencies for protecting routes.

Uses `HTTPBearer` (a plain `Authorization: Bearer <token>` header) rather
than `OAuth2PasswordBearer`, because the latter's `tokenUrl` contract
expects the login endpoint to accept `application/x-www-form-urlencoded`
`username`/`password` fields per the OAuth2 spec -- this API is a plain
JSON API, not a full OAuth2 provider, so `HTTPBearer` is the more honest
fit (it still renders an "Authorize" button in the Swagger docs).
"""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.features.users.models import User
from app.features.users.repository import UserRepository
from app.shared.exceptions import InvalidTokenError

_bearer_scheme = HTTPBearer(
    auto_error=True, description="Access token issued by /auth/login or /auth/register"
)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    decoded = decode_token(credentials.credentials)
    if decoded.token_type != "access":
        raise InvalidTokenError()

    user = UserRepository(db).get_by_id(decoded.subject)
    if user is None or not user.is_active:
        raise InvalidTokenError()

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
