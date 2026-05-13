from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_admin, require_manager
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=201,
    summary="Create a project (admin or manager)",
    responses={403: {"description": "Insufficient permissions"}},
)
async def create_project(
    data: ProjectCreate,
    current_user: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
):
    project = await project_service.create_project(db, data, current_user)
    await db.commit()
    await project_service.invalidate_after_create()
    return ProjectResponse.model_validate(project)


@router.get(
    "",
    response_model=dict,
    summary="List all projects",
)
async def list_projects(
    skip: int = 0,
    limit: int = 20,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await project_service.list_projects(db, skip=skip, limit=limit)
    return {"items": items, "total": total, "skip": skip, "limit": limit}


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get a project by ID",
    responses={404: {"description": "Not found"}},
)
async def get_project(
    project_id: int,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await project_service.get_project_response(db, project_id)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update a project (admin or manager; managers own only)",
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def update_project(
    project_id: int,
    data: ProjectUpdate,
    current_user: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
):
    project = await project_service.get_project_or_404(db, project_id)
    updated = await project_service.update_project(db, project, data, current_user)
    await db.commit()
    await project_service.invalidate_after_update(project_id)
    return ProjectResponse.model_validate(updated)


@router.delete(
    "/{project_id}",
    status_code=204,
    summary="Delete a project (admin only)",
    responses={403: {"description": "Admin required"}, 404: {"description": "Not found"}},
)
async def delete_project(
    project_id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    project = await project_service.get_project_or_404(db, project_id)
    await project_service.delete_project(db, project)
    await db.commit()
    await project_service.invalidate_after_delete(project_id)
