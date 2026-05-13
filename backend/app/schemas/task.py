from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.enums import TaskPriority, TaskStatus
from app.schemas.user import UserSummary


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300, examples=["Design landing page"])
    description: str | None = Field(None, examples=["Create wireframes and mockups."])
    priority: TaskPriority = Field(TaskPriority.MEDIUM, examples=["medium"])
    project_id: int = Field(..., examples=[1])
    assignee_id: int | None = Field(None, examples=[3])


class TaskUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=300, examples=["Design landing page v2"])
    description: str | None = Field(None, examples=["Updated description."])
    priority: TaskPriority | None = Field(None, examples=["high"])


class TaskStatusUpdate(BaseModel):
    status: TaskStatus = Field(..., examples=["in_progress"])


class TaskAssign(BaseModel):
    assignee_id: int | None = Field(None, examples=[3])


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str = Field(..., examples=["Design landing page"])
    description: str | None = Field(None, examples=["Create wireframes and mockups."])
    status: TaskStatus = Field(..., examples=["todo"])
    priority: TaskPriority = Field(..., examples=["medium"])
    project_id: int
    assignee_id: int | None = None
    assignee: UserSummary | None = None
    created_at: datetime
    updated_at: datetime


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    skip: int
    limit: int
