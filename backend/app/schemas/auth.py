from pydantic import BaseModel, EmailStr, Field

from app.enums import UserRole


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, examples=["jdoe"])
    email: EmailStr = Field(..., examples=["jdoe@example.com"])
    password: str = Field(..., min_length=8, examples=["s3cur3pass!"])
    role: UserRole = Field(UserRole.EMPLOYEE, examples=["employee"])


class LoginRequest(BaseModel):
    username: str = Field(..., examples=["jdoe"])
    password: str = Field(..., examples=["s3cur3pass!"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(3600, examples=[3600])
