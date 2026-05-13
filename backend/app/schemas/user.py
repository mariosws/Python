from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.enums import UserRole


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str = Field(..., examples=["jdoe"])
    email: EmailStr = Field(..., examples=["jdoe@example.com"])
    role: UserRole = Field(..., examples=["employee"])
    created_at: datetime


class UserUpdate(BaseModel):
    email: EmailStr | None = Field(None, examples=["newemail@example.com"])
    password: str | None = Field(None, min_length=8, examples=["newpass123!"])


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: UserRole
