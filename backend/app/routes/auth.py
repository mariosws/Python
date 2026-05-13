from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.database import get_db
from app.dependencies import get_current_user
from app.metrics import auth_login_attempts
from app.models.user import User
from app.schemas.auth import RegisterRequest, TokenResponse
from app.schemas.user import UserResponse
from app.services import auth_service, user_service

router = APIRouter(prefix="/auth", tags=["auth"])

_optional_bearer = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


async def _optional_current_user(
    token: str | None = Depends(_optional_bearer),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    if token is None:
        return None
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return await db.get(User, int(user_id))
    except (JWTError, ValueError):
        return None


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    summary="Register a new user",
    responses={409: {"description": "Username or email already exists"}},
)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
    requesting_user: User | None = Depends(_optional_current_user),
):
    total = await user_service.count_users(db)
    is_first_user = total == 0
    user = await auth_service.register_user(db, data, requesting_user=requesting_user, is_first_user=is_first_user)
    await db.commit()
    logger.info("user.registered", username=user.username, role=user.role)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive a JWT",
    responses={401: {"description": "Invalid credentials"}},
)
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    user = await auth_service.authenticate_user(db, form.username, form.password)
    if user is None:
        logger.warning("auth.login_failed", username=form.username)
        auth_login_attempts.labels(outcome="failure").inc()
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = auth_service.issue_token(user)
    auth_login_attempts.labels(outcome="success").inc()
    logger.info("auth.login_success", username=user.username, role=user.role)
    return TokenResponse(access_token=token, expires_in=3600)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user",
    responses={401: {"description": "Not authenticated"}},
)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
