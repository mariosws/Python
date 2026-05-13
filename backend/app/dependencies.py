from fastapi import Depends, HTTPException
from jose import JWTError
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token, oauth2_scheme
from app.database import get_db
from app.enums import UserRole
from app.models.user import User


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    try:
        payload = decode_token(token)
        user_id: str = payload.get("sub")
        if user_id is None:
            raise JWTError("missing sub")
    except JWTError as exc:
        logger.warning("auth.token_invalid", reason=str(exc))
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = await db.get(User, int(user_id))
    if user is None:
        logger.warning("auth.token_user_not_found", user_id=user_id)
        raise HTTPException(status_code=401, detail="User not found")

    logger.info("auth.token_valid", user_id=user_id, username=user.username, role=user.role)
    return user


def require_roles(*allowed: UserRole):
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return checker


require_admin = require_roles(UserRole.ADMIN)
require_manager = require_roles(UserRole.ADMIN, UserRole.MANAGER)
