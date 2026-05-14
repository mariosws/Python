import hashlib
import json

from fastapi import HTTPException
from loguru import logger
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.enums import AuditAction, UserRole
from app.models.student import Student
from app.models.user import User
from app.schemas.student import (
    StudentCreate,
    StudentFilters,
    StudentListResponse,
    StudentResponse,
    StudentSelfUpdate,
    StudentUpdate,
)
from app.services import audit_service


def _get_cache():
    from app.main import cache
    return cache


def _get_metrics():
    from app.metrics import students_created, students_updated
    return students_created, students_updated


def _filters_hash(filters: StudentFilters) -> str:
    raw = json.dumps(filters.model_dump(exclude={"skip", "limit"}), sort_keys=True, default=str)
    return hashlib.md5(raw.encode()).hexdigest()[:12]


async def get_student_or_404(db: AsyncSession, student_id: int) -> Student:
    result = await db.execute(
        select(Student).where(Student.id == student_id).options(selectinload(Student.user))
    )
    student = result.scalar_one_or_none()
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


async def get_student_response(db: AsyncSession, student_id: int) -> StudentResponse:
    key = f"student:{student_id}"
    cache = _get_cache()
    cached = await cache.get_json(key)
    if cached:
        logger.info("cache.hit", key=key)
        return StudentResponse.model_validate(cached)
    logger.info("cache.miss", key=key)
    student = await get_student_or_404(db, student_id)
    resp = StudentResponse.model_validate(student)
    await cache.set_json(key, resp.model_dump(mode="json"))
    return resp


async def get_student_by_user_id(db: AsyncSession, user_id: int) -> Student | None:
    result = await db.execute(
        select(Student).where(Student.user_id == user_id).options(selectinload(Student.user))
    )
    return result.scalar_one_or_none()


async def list_students(db: AsyncSession, filters: StudentFilters) -> StudentListResponse:
    fhash = _filters_hash(filters)
    key = f"students:list:{fhash}:{filters.skip}:{filters.limit}"
    cache = _get_cache()
    cached = await cache.get_json(key)
    if cached:
        logger.info("cache.hit", key=key)
        return StudentListResponse.model_validate(cached)
    logger.info("cache.miss", key=key)

    query = select(Student).options(selectinload(Student.user))
    count_query = select(func.count()).select_from(Student)

    if filters.department is not None:
        query = query.where(Student.department == filters.department)
        count_query = count_query.where(Student.department == filters.department)
    if filters.year_of_study is not None:
        query = query.where(Student.year_of_study == filters.year_of_study)
        count_query = count_query.where(Student.year_of_study == filters.year_of_study)
    if filters.min_gpa is not None:
        query = query.where(Student.gpa >= filters.min_gpa)
        count_query = count_query.where(Student.gpa >= filters.min_gpa)
    if filters.max_gpa is not None:
        query = query.where(Student.gpa <= filters.max_gpa)
        count_query = count_query.where(Student.gpa <= filters.max_gpa)
    if filters.is_active is not None:
        query = query.where(Student.is_active == filters.is_active)
        count_query = count_query.where(Student.is_active == filters.is_active)
    if filters.search:
        term = f"%{filters.search}%"
        search_clause = or_(
            Student.first_name.ilike(term),
            Student.last_name.ilike(term),
            Student.student_number.ilike(term),
        )
        query = query.where(search_clause)
        count_query = count_query.where(search_clause)

    sort_col = {
        "gpa": Student.gpa,
        "last_name": Student.last_name,
        "enrollment_date": Student.enrollment_date,
    }.get(filters.sort_by or "", Student.id)
    order_fn = desc if filters.order == "desc" else asc
    query = query.order_by(order_fn(sort_col))

    total = (await db.execute(count_query)).scalar_one()
    rows = (await db.execute(query.offset(filters.skip).limit(filters.limit))).scalars().all()

    items = [StudentResponse.model_validate(s) for s in rows]
    result = StudentListResponse(items=items, total=total, skip=filters.skip, limit=filters.limit)
    await cache.set_json(key, result.model_dump(mode="json"))
    return result


async def create_student(db: AsyncSession, payload: StudentCreate, actor: User) -> Student:
    if payload.user_id is not None:
        if await db.get(User, payload.user_id) is None:
            raise HTTPException(status_code=404, detail="User not found")

    student = Student(**payload.model_dump())
    db.add(student)
    await db.flush()

    await audit_service.record(
        db, actor=actor, entity_type="student", entity_id=student.id,
        action=AuditAction.CREATE,
        changes={k: {"old": None, "new": v} for k, v in payload.model_dump().items() if v is not None},
    )
    await db.commit()
    await db.refresh(student)

    sc, _ = _get_metrics()
    sc.inc()
    logger.info("student.created", student_id=student.id, student_number=student.student_number)
    await _get_cache().delete_pattern("students:list:*")
    return student


async def update_student(db: AsyncSession, student: Student, payload: StudentUpdate, actor: User) -> Student:
    updates = payload.model_dump(exclude_unset=True)
    return await _apply_update(db, student, updates, actor)


async def self_update_student(db: AsyncSession, current_user: User, payload: StudentSelfUpdate) -> Student:
    student = await get_student_by_user_id(db, current_user.id)
    if student is None:
        raise HTTPException(status_code=404, detail="No student profile linked to your account")
    updates = payload.model_dump(exclude_unset=True)
    return await _apply_update(db, student, updates, current_user)


async def _apply_update(db: AsyncSession, student: Student, updates: dict, actor: User) -> Student:
    before = {k: getattr(student, k) for k in updates}
    for k, v in updates.items():
        setattr(student, k, v)
    await db.flush()

    diff = audit_service.compute_diff(before, updates)
    if diff:
        await audit_service.record(
            db, actor=actor, entity_type="student", entity_id=student.id,
            action=AuditAction.UPDATE, changes=diff,
        )
        _, su = _get_metrics()
        su.inc()

    await db.commit()
    await db.refresh(student)
    logger.info("student.updated", student_id=student.id)
    await _get_cache().delete(f"student:{student.id}")
    await _get_cache().delete_pattern("students:list:*")
    return student


async def delete_student(db: AsyncSession, student: Student, actor: User) -> None:
    snapshot = {c.name: str(getattr(student, c.name)) if hasattr(getattr(student, c.name), 'isoformat') else getattr(student, c.name) for c in student.__table__.columns}
    student_id = student.id
    await audit_service.record(
        db, actor=actor, entity_type="student", entity_id=student_id,
        action=AuditAction.DELETE, changes={"deleted": snapshot},
    )
    await db.delete(student)
    await db.flush()
    await db.commit()
    logger.info("student.deleted", student_id=student_id)
    await _get_cache().delete(f"student:{student_id}")
    await _get_cache().delete_pattern("students:list:*")
