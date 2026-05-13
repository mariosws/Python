from fastapi import HTTPException
from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import TaskPriority, TaskStatus, UserRole
from app.models.task import Task
from app.models.user import User
from app.schemas.task import TaskAssign, TaskCreate, TaskUpdate

ALLOWED_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.TODO: {TaskStatus.IN_PROGRESS},
    TaskStatus.IN_PROGRESS: {TaskStatus.DONE},
    TaskStatus.DONE: {TaskStatus.IN_PROGRESS},  # reopen — manager/admin only
}


async def get_task_or_404(db: AsyncSession, task_id: int) -> Task:
    result = await db.execute(
        select(Task).where(Task.id == task_id).options(selectinload(Task.assignee))
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


async def list_tasks(
    db: AsyncSession,
    requesting_user: User,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    project_id: int | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[Task], int]:
    query = select(Task)
    count_query = select(func.count()).select_from(Task)

    # Employees see only their assigned tasks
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
    return list(result.scalars().all()), total


async def get_task_for_user(db: AsyncSession, task_id: int, requesting_user: User) -> Task:
    task = await get_task_or_404(db, task_id)
    if requesting_user.role == UserRole.EMPLOYEE and task.assignee_id != requesting_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return task


async def create_task(db: AsyncSession, data: TaskCreate, requesting_user: User) -> Task:
    # Validate assignee exists if provided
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
    logger.info("task.created", task_id=task.id, title=task.title)
    return task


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


async def update_status(
    db: AsyncSession,
    task: Task,
    new_status: TaskStatus,
    requesting_user: User,
) -> Task:
    current = task.status

    # Validate transition
    if new_status not in ALLOWED_TRANSITIONS.get(current, set()):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot transition from '{current}' to '{new_status}'",
        )

    # Reopen (done -> in_progress) requires manager or admin
    if current == TaskStatus.DONE and new_status == TaskStatus.IN_PROGRESS:
        if requesting_user.role == UserRole.EMPLOYEE:
            raise HTTPException(status_code=403, detail="Only managers and admins can reopen tasks")

    # Employees can only update their own assigned tasks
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
    await db.delete(task)
    await db.flush()
