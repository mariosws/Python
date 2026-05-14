from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.enums import AcademicYear, Department
from app.schemas.user import UserSummary


class StudentCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100, examples=["Jane"])
    last_name: str = Field(..., min_length=1, max_length=100, examples=["Doe"])
    date_of_birth: date | None = Field(None, examples=["2002-05-15"])
    gender: str | None = Field(None, max_length=20, examples=["female"])
    student_number: str = Field(..., min_length=3, max_length=20, examples=["ST2026001"])
    department: Department = Field(..., examples=["computer_science"])
    year_of_study: AcademicYear = Field(..., examples=["1"])
    gpa: float = Field(0.0, ge=0.0, le=4.0, examples=[3.5])
    enrollment_date: date | None = Field(None, examples=["2024-09-01"])
    phone: str | None = Field(None, max_length=30, examples=["+1-555-0100"])
    address: str | None = Field(None, examples=["123 Main St, Cairo"])
    is_active: bool = Field(True, examples=[True])
    user_id: int | None = Field(None, examples=[2])


class StudentUpdate(BaseModel):
    first_name: str | None = Field(None, min_length=1, max_length=100)
    last_name: str | None = Field(None, min_length=1, max_length=100)
    date_of_birth: date | None = None
    gender: str | None = Field(None, max_length=20)
    student_number: str | None = Field(None, min_length=3, max_length=20)
    department: Department | None = None
    year_of_study: AcademicYear | None = None
    gpa: float | None = Field(None, ge=0.0, le=4.0)
    enrollment_date: date | None = None
    phone: str | None = Field(None, max_length=30)
    address: str | None = None
    is_active: bool | None = None
    user_id: int | None = None


class StudentSelfUpdate(BaseModel):
    """Students may only update phone and address on their own profile."""
    model_config = ConfigDict(extra="forbid")

    phone: str | None = Field(None, max_length=30, examples=["+1-555-0101"])
    address: str | None = Field(None, examples=["456 New St, Alexandria"])


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    first_name: str
    last_name: str
    date_of_birth: date | None
    gender: str | None
    student_number: str
    department: Department
    year_of_study: AcademicYear
    gpa: float
    enrollment_date: date | None
    phone: str | None
    address: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime | None
    user: UserSummary | None = None


class StudentFilters(BaseModel):
    department: Department | None = None
    year_of_study: AcademicYear | None = None
    min_gpa: float | None = Field(None, ge=0.0, le=4.0)
    max_gpa: float | None = Field(None, ge=0.0, le=4.0)
    search: str | None = None
    is_active: bool | None = None
    sort_by: str | None = Field(None, pattern="^(gpa|last_name|enrollment_date)$")
    order: str | None = Field("asc", pattern="^(asc|desc)$")
    skip: int = Field(0, ge=0)
    limit: int = Field(20, ge=1, le=100)


class StudentListResponse(BaseModel):
    items: list[StudentResponse]
    total: int
    skip: int
    limit: int
