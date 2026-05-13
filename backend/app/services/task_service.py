import hashlib
import json

from fastapi import HTTPException
from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.enums import TaskPriority, TaskStatus, UserRole
from app.metrics import tasks_created
from app.models.task import Task
from app.models.user import User
from app.schemas.task import TaskAssign, TaskCreate, TaskResponse, TaskUpdate

ALLOWED_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.TODO: {TaskStatus.IN_PROGRESS},
    TaskStatus.IN_PROGRESS: {TaskStatus.DONE},
    TaskStatus.DONE: {TaskStatus.IN_PROGRESS},  # reopen — manager/admin only
}


def _get_cache():
    from app.main import cache
    return cache


def _filters_hash(status, priority, assignee_id, project_id) -> str:
    raw = json.dumps([str(status), str(priority), str(assignee_id), str(project_id)], sort_keys=True)
    return hashlib.md5(raw.encode()).hexdigest()[:8]


async def get_task_or_404(db: AsyncSession, task_id: int) -> Task:
    """Always returns ORM Task — used by mutation routes."""
    result = await db.execute(
        select(Task).where(Task.id == task_id).options(selectinload(Task.assignee))
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


async def get_task_response(db: AsyncSession, task_id: int) -> TaskResponse:
    """Cache-aside read — used by GET /tasks/{id}."""
    key = f"task:{task_id}"
    cache = _get_cache()
    cached = await cache.get_json(key)
    if cached:
        logger.info("cache.hit", key=key)
        return TaskResponse.model_validate(cached)
    logger.info("cache.miss", key=key)
    task = await get_task_or_404(db, task_id)
    resp = TaskResponse.model_validate(task)
    await cache.set_json(key, resp.model_dump(mode="json"))
    return resp


async def list_tasks(
    db: AsyncSession,
    requesting_user: User,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    project_id: int | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[TaskResponse], int]:
    fhash = _filters_hash(status, priority, assignee_id, project_id)
    key = f"tasks:list:{requesting_user.id}:{fhash}:{skip}:{limit}"
    cache = _get_cache()
    cached = await cache.get_json(key)
    if cached:
        logger.info("cache.hit", key=key)
        return [TaskResponse.model_validate(t) for t in cached["items"]], cached["total"]  # type: ignore[return-value]

    logger.info("cache.miss", key=key)
    query = select(Task)
    count_query = select(func.count()).select_from(Task)

    if requesting_user.role == UserRole.EMPLOYEE:
        query = query.where(Task.assignee_id == requesting_user.id)
        count_query = count_query.where(Task.assignee_id == requesting_user.id)

    if status is not None:
        query = query.where(Task.status == status)
        count_query = count_query.where(Task.status == status)
    if priority is not None:
        query = query.where(Task.priority == priority)
        count_query = count_query.where(Task.priority == priority)
    if assignee_id is not None:
        query = query.where(Task.assignee_id == assignee_id)
        count_query = count_query.where(Task.assignee_id == assignee_id)
    if project_id is not None:
        query = query.where(Task.project_id == project_id)
        count_query = count_query.where(Task.project_id == project_id)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(query.options(selectinload(Task.assignee)).offset(skip).limit(limit))
    tasks = list(result.scalars().all())

    resp_items = [TaskResponse.model_validate(t) for t in tasks]
    await cache.set_json(key, {"items": [t.model_dump(mode="json") for t in resp_items], "total": total})
    return resp_items, total


async def get_task_for_user(db: AsyncSession, task_id: int, requesting_user: User) -> TaskResponse:
    """Cache-aside read with employee visibility check — used by GET /tasks/{id}."""
    resp = await get_task_response(db, task_id)
    if requesting_user.role == UserRole.EMPLOYEE and resp.assignee_id != requesting_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return resp


async def create_task(db: AsyncSession, data: TaskCreate, requesting_user: User) -> Task:
    if data.assignee_id is not None:
        assignee = await db.get(User, data.assignee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assignee not found")

    task = Task(
        title=data.title,
        description=data.description,
        priority=data.priority,
        project_id=data.project_id,
        assignee_id=data.assignee_id,
        status=TaskStatus.TODO,
    )
    db.add(task)
    await db.flush()
    await db.refresh(task)
    tasks_created.inc()
    logger.info("task.created", task_id=task.id, title=task.title)
    return task


async def invalidate_after_create() -> None:
    await _get_cache().delete_pattern("tasks:list:*")


async def update_task(db: AsyncSession, task: Task, data: TaskUpdate) -> Task:
    if data.title is not None:
        task.title = data.title
    if data.description is not None:
        task.description = data.description
    if data.priority is not None:
        task.priority = data.priority
    await db.flush()
    await db.refresh(task)
    return task


async def invalidate_after_update(task_id: int) -> None:
    cache = _get_cache()
    await cache.delete(f"task:{task_id}")
    await cache.delete_pattern("tasks:list:*")


async def update_status(
    db: AsyncSession,
    task: Task,
    new_status: TaskStatus,
    requesting_user: User,
) -> Task:
    current = task.status

    if new_status not in ALLOWED_TRANSITIONS.get(current, set()):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot transition from '{current}' to '{new_status}'",
        )

    if current == TaskStatus.DONE and new_status == TaskStatus.IN_PROGRESS:
        if requesting_user.role == UserRole.EMPLOYEE:
            raise HTTPException(status_code=403, detail="Only managers and admins can reopen tasks")

    if requesting_user.role == UserRole.EMPLOYEE and task.assignee_id != requesting_user.id:
        raise HTTPException(status_code=403, detail="Employees can only update their own tasks")

    task.status = new_status
    await db.flush()
    await db.refresh(task)
    logger.info("task.status_changed", task_id=task.id, from_status=current, to_status=new_status)
    return task


async def assign_task(db: AsyncSession, task: Task, data: TaskAssign) -> Task:
    if data.assignee_id is not None:
        assignee = await db.get(User, data.assignee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assignee not found")
    task.assignee_id = data.assignee_id
    await db.flush()
    await db.refresh(task)
    return task


async def delete_task(db: AsyncSession, task: Task) -> None:
    task_id = task.id
    await db.delete(task)
    await db.flush()
    logger.info("task.deleted", task_id=task_id)


async def invalidate_after_delete(task_id: int) -> None:
    cache = _get_cache()
    await cache.delete(f"task:{task_id}")
    await cache.delete_pattern("tasks:list:*")
