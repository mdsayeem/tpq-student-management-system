from datetime import date
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class AttendanceCreate(BaseModel):
    student_id: int = Field(
        gt=0
    )

    attendance_date: date

    status: str = Field(
        min_length=4,
        max_length=20
    )

    remarks: Optional[str] = Field(
        default=None,
        max_length=255
    )


class AttendanceUpdate(BaseModel):
    attendance_date: Optional[date] = None

    status: Optional[str] = Field(
        default=None,
        min_length=4,
        max_length=20
    )

    remarks: Optional[str] = Field(
        default=None,
        max_length=255
    )


class AttendanceResponse(BaseModel):
    id: int
    student_id: int
    attendance_date: date
    status: str
    remarks: Optional[str]
    recorded_by: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class AttendanceDeleteResponse(BaseModel):
    message: str
    deleted_attendance_id: int
