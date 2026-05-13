from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_manager
from app.enums import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.task import (
    TaskAssign,
    TaskCreate,
    TaskListResponse,
    TaskResponse,
    TaskStatusUpdate,
    TaskUpdate,
)
from app.services import task_service

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post(
    "",
    response_model=TaskResponse,
    status_code=201,
    summary="Create a task (admin or manager)",
    responses={403: {"description": "Insufficient permissions"}, 404: {"description": "Assignee not found"}},
)
async def create_task(
    data: TaskCreate,
    current_user: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
):
    task = await task_service.create_task(db, data, current_user)
    await db.commit()
    await db.refresh(task)
    await task_service.invalidate_after_create()
    return TaskResponse.model_validate(task)


@router.get(
    "",
    response_model=TaskListResponse,
    summary="List tasks (employees see only their own)",
)
async def list_tasks(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    project_id: int | None = None,
    skip: int = 0,
    limit: int = Query(default=20, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await task_service.list_tasks(
        db,
        requesting_user=current_user,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    return TaskListResponse(items=items, total=total, skip=skip, limit=limit)


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get a task by ID (employees: only if assigned)",
    responses={403: {"description": "Access denied"}, 404: {"description": "Not found"}},
)
async def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await task_service.get_task_for_user(db, task_id, current_user)


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update task fields (admin or manager)",
    responses={403: {"description": "Insufficient permissions"}, 404: {"description": "Not found"}},
)
async def update_task(
    task_id: int,
    data: TaskUpdate,
    _: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
):
    task = await task_service.get_task_or_404(db, task_id)
    updated = await task_service.update_task(db, task, data)
    await db.commit()
    await task_service.invalidate_after_update(task_id)
    return TaskResponse.model_validate(updated)


@router.patch(
    "/{task_id}/status",
    response_model=TaskResponse,
    summary="Change task status (row-level rules apply)",
    responses={
        403: {"description": "Forbidden"},
        404: {"description": "Not found"},
        409: {"description": "Invalid status transition"},
    },
)
async def change_status(
    task_id: int,
    payload: TaskStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    task = await task_service.get_task_or_404(db, task_id)
    updated = await task_service.update_status(db, task, payload.status, current_user)
    await db.commit()
    await task_service.invalidate_after_update(task_id)
    return TaskResponse.model_validate(updated)


@router.patch(
    "/{task_id}/assign",
    response_model=TaskResponse,
    summary="Assign a task to a user (admin or manager)",
    responses={403: {"description": "Insufficient permissions"}, 404: {"description": "Not found"}},
)
async def assign_task(
    task_id: int,
    payload: TaskAssign,
    _: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
):
    task = await task_service.get_task_or_404(db, task_id)
    updated = await task_service.assign_task(db, task, payload)
    await db.commit()
    await task_service.invalidate_after_update(task_id)
    return TaskResponse.model_validate(updated)


@router.delete(
    "/{task_id}",
    status_code=204,
    summary="Delete a task (admin or manager)",
    responses={403: {"description": "Insufficient permissions"}, 404: {"description": "Not found"}},
)
async def delete_task(
    task_id: int,
    _: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
):
    task = await task_service.get_task_or_404(db, task_id)
    await task_service.delete_task(db, task)
    await db.commit()
    await task_service.invalidate_after_delete(task_id)
