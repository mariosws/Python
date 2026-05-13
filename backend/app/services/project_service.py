from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import UserRole
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate


async def get_project_or_404(db: AsyncSession, project_id: int) -> Project:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


async def list_projects(db: AsyncSession, skip: int = 0, limit: int = 20) -> tuple[list[Project], int]:
    total_result = await db.execute(select(func.count()).select_from(Project))
    total = total_result.scalar_one()
    result = await db.execute(select(Project).offset(skip).limit(limit))
    return list(result.scalars().all()), total


async def create_project(db: AsyncSession, data: ProjectCreate, owner: User) -> Project:
    project = Project(name=data.name, description=data.description, owner_id=owner.id)
    db.add(project)
    await db.flush()
    await db.refresh(project)
    return project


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


async def delete_project(db: AsyncSession, project: Project) -> None:
    await db.delete(project)
    await db.flush()
