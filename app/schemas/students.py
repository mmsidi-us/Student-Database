# app/schemas/students.py
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class StudentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    major: str | None = Field(default=None, max_length=120)
    gpa: float | None = Field(default=None, ge=0.0, le=4.0)
    grade_level: str | None = Field(default=None, max_length=50)
    is_enrolled: bool = True


class StudentUpdate(BaseModel):
    """Full replacement (PUT): name and email required; major and gpa optional."""

    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    major: str | None = Field(default=None, max_length=120)
    gpa: float | None = Field(default=None, ge=0.0, le=4.0)
    grade_level: str | None = Field(default=None, max_length=50)
    is_enrolled: bool = True


class StudentPatch(BaseModel):
    """Partial update (PATCH): all fields optional."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    major: str | None = Field(default=None, max_length=120)
    gpa: float | None = Field(default=None, ge=0.0, le=4.0)
    grade_level: str | None = Field(default=None, max_length=50)
    is_enrolled: bool | None = None


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    major: str | None = None
    gpa: float | None = None
    grade_level: str | None = None
    is_enrolled: bool
    created_at: datetime
    updated_at: datetime
