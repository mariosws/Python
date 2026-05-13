from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.enums import UserRole
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "",
    response_model=dict,
    summary="List all users (admin only)",
    responses={403: {"description": "Admin required"}},
)
async def list_users(
    skip: int = 0,
    limit: int = 20,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    users, total = await user_service.list_users(db, skip=skip, limit=limit)
    return {"items": [UserResponse.model_validate(u) for u in users], "total": total, "skip": skip, "limit": limit}


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID (admin or self)",
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != UserRole.ADMIN and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return await user_service.get_user_or_404(db, user_id)


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update a user (admin or self; self cannot change role)",
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def update_user(
    user_id: int,
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != UserRole.ADMIN and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    user = await user_service.get_user_or_404(db, user_id)
    updated = await user_service.update_user(db, user, data, current_user)
    await db.commit()
    return updated


@router.delete(
    "/{user_id}",
    status_code=204,
    summary="Delete a user (admin only)",
    responses={403: {"description": "Admin required"}, 404: {"description": "Not found"}},
)
async def delete_user(
    user_id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    user = await user_service.get_user_or_404(db, user_id)
    await user_service.delete_user(db, user)
    await db.commit()
