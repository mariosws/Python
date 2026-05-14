from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.enums import UserRole
from app.models.user import User
from app.schemas.student import (
    StudentCreate,
    StudentFilters,
    StudentListResponse,
    StudentResponse,
    StudentSelfUpdate,
    StudentUpdate,
)
from app.services import student_service

router = APIRouter(prefix="/students", tags=["students"])


@router.post(
    "",
    response_model=StudentResponse,
    status_code=201,
    summary="Create a student record (admin only)",
    responses={403: {"description": "Admin required"}, 409: {"description": "Duplicate student number"}},
)
async def create_student(
    payload: StudentCreate,
    actor: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    return await student_service.create_student(db, payload, actor)


@router.get(
    "",
    response_model=StudentListResponse,
    summary="List students with filters (admin only)",
    responses={403: {"description": "Admin required"}},
)
async def list_students(
    filters: StudentFilters = Depends(),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    return await student_service.list_students(db, filters)


@router.get(
    "/me",
    response_model=StudentResponse,
    summary="Get own student profile",
    responses={404: {"description": "No linked profile"}},
)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    student = await student_service.get_student_by_user_id(db, current_user.id)
    if student is None:
        raise HTTPException(status_code=404, detail="No student profile linked to your account")
    return StudentResponse.model_validate(student)


@router.get(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Get student by ID",
    responses={403: {"description": "Access denied"}, 404: {"description": "Not found"}},
)
async def get_student(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    resp = await student_service.get_student_response(db, student_id)
    if current_user.role == UserRole.STUDENT:
        if resp.user_id is None or resp.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="You can only access your own profile")
    return resp


@router.put(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Full update of a student record (admin only)",
    responses={403: {"description": "Admin required"}, 404: {"description": "Not found"}},
)
async def update_student(
    student_id: int,
    payload: StudentUpdate,
    actor: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    student = await student_service.get_student_or_404(db, student_id)
    return await student_service.update_student(db, student, payload, actor)


@router.patch(
    "/me",
    response_model=StudentResponse,
    summary="Partially update own profile (phone, address only for students)",
    responses={404: {"description": "No linked profile"}},
)
async def self_update(
    payload: StudentSelfUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await student_service.self_update_student(db, current_user, payload)


@router.delete(
    "/{student_id}",
    status_code=204,
    summary="Delete a student record (admin only)",
    responses={403: {"description": "Admin required"}, 404: {"description": "Not found"}},
)
async def delete_student(
    student_id: int,
    actor: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    student = await student_service.get_student_or_404(db, student_id)
    await student_service.delete_student(db, student, actor)
