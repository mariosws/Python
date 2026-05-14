from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import require_admin
from app.enums import AuditAction
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.audit_log import AuditLogResponse

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get(
    "",
    response_model=dict,
    summary="List audit logs (admin only)",
    responses={403: {"description": "Admin required"}},
)
async def list_audit_logs(
    actor_user_id: int | None = None,
    entity_type: str | None = None,
    entity_id: int | None = None,
    action: AuditAction | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    skip: int = 0,
    limit: int = 50,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(AuditLog).order_by(desc(AuditLog.created_at))
    if actor_user_id is not None:
        query = query.where(AuditLog.actor_user_id == actor_user_id)
    if entity_type is not None:
        query = query.where(AuditLog.entity_type == entity_type)
    if entity_id is not None:
        query = query.where(AuditLog.entity_id == entity_id)
    if action is not None:
        query = query.where(AuditLog.action == action)
    if from_date is not None:
        query = query.where(AuditLog.created_at >= from_date)
    if to_date is not None:
        query = query.where(AuditLog.created_at <= to_date)

    rows = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
    return {"items": [AuditLogResponse.model_validate(r) for r in rows], "skip": skip, "limit": limit}


@router.get(
    "/students/{student_id}",
    response_model=dict,
    summary="Audit history for a specific student (admin only)",
    responses={403: {"description": "Admin required"}},
)
async def student_audit_history(
    student_id: int,
    skip: int = 0,
    limit: int = 50,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(AuditLog)
        .where(AuditLog.entity_type == "student", AuditLog.entity_id == student_id)
        .order_by(desc(AuditLog.created_at))
        .offset(skip)
        .limit(limit)
    )
    rows = (await db.execute(query)).scalars().all()
    return {"items": [AuditLogResponse.model_validate(r) for r in rows], "skip": skip, "limit": limit}
