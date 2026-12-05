import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.db.models import UserRow
from app.security import decode_access_token

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_session, scope="function"),
) -> UserRow:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        username = decode_access_token(credentials.credentials)
    except (jwt.PyJWTError, RuntimeError):
        raise unauthorized from None
    user = session.scalar(select(UserRow).where(UserRow.username == username))
    if user is None or not user.is_active:
        raise unauthorized
    return user


def require_admin(user: UserRow = Depends(get_current_user)) -> UserRow:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator role required")
    return user