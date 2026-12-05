import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.database import get_session
from app.db.models import UserRow
from app.models import LoginRequest, TokenResponse, UserResponse
from app.security import DUMMY_HASH, create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])
logger = structlog.get_logger()


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Session = Depends(get_session, scope="function")):
    user = session.scalar(select(UserRow).where(UserRow.username == payload.username))
    hash_to_check = user.hashed_password if user else DUMMY_HASH
    valid_password = verify_password(payload.password, hash_to_check)
    if user is None or not user.is_active or not valid_password:
        logger.warning("login_rejected", error_type="InvalidCredentials")
        raise HTTPException(status_code=401, detail="Invalid username or password", headers={"WWW-Authenticate": "Bearer"})
    token, expires_in = create_access_token(user.username)
    logger.info("login_succeeded", username=user.username, role=user.role)
    return TokenResponse(access_token=token, expires_in=expires_in)


@router.get("/me", response_model=UserResponse)
def profile(user: UserRow = Depends(get_current_user)):
    return user