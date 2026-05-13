from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200, examples=["Website Redesign"])
    description: str | None = Field(None, examples=["Revamp the public-facing website."])


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200, examples=["Website Redesign v2"])
    description: str | None = Field(None, examples=["Updated description."])


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str = Field(..., examples=["Website Redesign"])
    description: str | None = Field(None, examples=["Revamp the public-facing website."])
    owner_id: int
    created_at: datetime
    updated_at: datetime
