from fastapi import HTTPException
from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import UserRole
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate


def _get_cache():
    from app.main import cache
    return cache


async def get_project_or_404(db: AsyncSession, project_id: int) -> Project:
    """Always returns ORM Project — used by mutation routes."""
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


async def get_project_response(db: AsyncSession, project_id: int) -> ProjectResponse:
    """Cache-aside read — used by GET /projects/{id}."""
    key = f"project:{project_id}"
    cache = _get_cache()
    cached = await cache.get_json(key)
    if cached:
        logger.info("cache.hit", key=key)
        return ProjectResponse.model_validate(cached)
    logger.info("cache.miss", key=key)
    project = await get_project_or_404(db, project_id)
    resp = ProjectResponse.model_validate(project)
    await cache.set_json(key, resp.model_dump(mode="json"))
    return resp


async def list_projects(
    db: AsyncSession, skip: int = 0, limit: int = 20
) -> tuple[list[ProjectResponse], int]:
    key = f"projects:list:{skip}:{limit}"
    cache = _get_cache()
    cached = await cache.get_json(key)
    if cached:
        logger.info("cache.hit", key=key)
        return [ProjectResponse.model_validate(p) for p in cached["items"]], cached["total"]
    logger.info("cache.miss", key=key)

    total_result = await db.execute(select(func.count()).select_from(Project))
    total = total_result.scalar_one()
    result = await db.execute(select(Project).offset(skip).limit(limit))
    projects = list(result.scalars().all())
    items = [ProjectResponse.model_validate(p) for p in projects]

    await cache.set_json(key, {
        "items": [p.model_dump(mode="json") for p in items],
        "total": total,
    })
    return items, total


async def create_project(db: AsyncSession, data: ProjectCreate, owner: User) -> Project:
    project = Project(name=data.name, description=data.description, owner_id=owner.id)
    db.add(project)
    await db.flush()
    await db.refresh(project)
    logger.info("project.created", project_id=project.id, name=project.name)
    return project


async def invalidate_after_create() -> None:
    await _get_cache().delete_pattern("projects:list:*")


async def update_project(
    db: AsyncSession,
    project: Project,
    data: ProjectUpdate,
    requesting_user: User,
) -> Project:
    if requesting_user.role == UserRole.MANAGER and project.owner_id != requesting_user.id:
        raise HTTPException(status_code=403, detail="Managers can only update their own projects")
    if data.name is not None:
        project.name = data.name
    if data.description is not None:
        project.description = data.description
    await db.flush()
    await db.refresh(project)
    return project


async def invalidate_after_update(project_id: int) -> None:
    cache = _get_cache()
    await cache.delete(f"project:{project_id}")
    await cache.delete_pattern("projects:list:*")


async def delete_project(db: AsyncSession, project: Project) -> None:
    project_id = project.id
    await db.delete(project)
    await db.flush()
    logger.info("project.deleted", project_id=project_id)


async def invalidate_after_delete(project_id: int) -> None:
    cache = _get_cache()
    await cache.delete(f"project:{project_id}")
    await cache.delete_pattern("projects:list:*")
    await cache.delete_pattern("tasks:list:*")
