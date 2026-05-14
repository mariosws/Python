from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password, create_access_token
from app.enums import UserRole
from app.models.user import User
from app.schemas.auth import RegisterRequest


async def register_user(
    db: AsyncSession,
    data: RegisterRequest,
    is_first_user: bool = False,
) -> User:
    role = UserRole.ADMIN if is_first_user else UserRole.STUDENT
    user = User(
        username=data.username,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=role,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, username: str, password: str) -> User | None:
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if user is None:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def issue_token(user: User) -> str:
    return create_access_token(
        subject=str(user.id),
        username=user.username,
        role=user.role,
    )
