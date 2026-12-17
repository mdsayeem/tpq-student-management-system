from datetime import date
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class TeacherNoteCreate(BaseModel):
    student_id: int = Field(
        gt=0
    )

    category: str = Field(
        min_length=3,
        max_length=30
    )

    note: str = Field(
        min_length=3,
        max_length=2000
    )

    visibility: str = Field(
        default="parent_visible",
        min_length=3,
        max_length=30
    )

    note_date: date


class TeacherNoteUpdate(BaseModel):
    category: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=30
    )

    note: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=2000
    )

    visibility: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=30
    )

    note_date: Optional[date] = None


class TeacherNoteResponse(BaseModel):
    id: int
    student_id: int
    category: str
    note: str
    visibility: str
    note_date: date
    recorded_by: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class TeacherNoteDeleteResponse(BaseModel):
    message: str
    deleted_note_id: int
