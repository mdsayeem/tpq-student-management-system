from datetime import date
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class StudentCreate(BaseModel):
    photo_data: Optional[str] = Field(default=None, max_length=750000)
    student_code: str = Field(
        min_length=2,
        max_length=50
    )

    full_name: str = Field(
        min_length=2,
        max_length=100
    )

    gender: str = Field(
        min_length=1,
        max_length=20
    )

    date_of_birth: date

    address: Optional[str] = Field(
        default=None,
        max_length=255
    )

    parent_id: int = Field(
        gt=0
    )

    teacher_id: int = Field(
        gt=0
    )

    status: str = Field(
        default="active",
        min_length=3,
        max_length=20
    )


class StudentUpdate(BaseModel):
    photo_data: Optional[str] = Field(default=None, max_length=750000)
    student_code: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=50
    )

    full_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    gender: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=20
    )

    date_of_birth: Optional[date] = None

    address: Optional[str] = Field(
        default=None,
        max_length=255
    )

    parent_id: Optional[int] = Field(
        default=None,
        gt=0
    )

    teacher_id: Optional[int] = Field(
        default=None,
        gt=0
    )


class StudentStatusUpdate(BaseModel):
    status: str = Field(
        min_length=3,
        max_length=20
    )


class StudentResponse(BaseModel):
    photo_data: Optional[str] = None
    id: int
    student_code: str
    full_name: str
    gender: str
    date_of_birth: date
    address: Optional[str]
    parent_id: int
    teacher_id: int
    status: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class StudentStatusResponse(BaseModel):
    message: str
    student: StudentResponse
