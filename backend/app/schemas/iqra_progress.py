from datetime import date
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class IqraProgressCreate(BaseModel):
    student_id: int = Field(
        gt=0
    )

    iqra_level: int = Field(
        ge=1,
        le=6
    )

    page_number: int = Field(
        gt=0
    )

    reading_quality: str = Field(
        min_length=3,
        max_length=20
    )

    remarks: Optional[str] = Field(
        default=None,
        max_length=500
    )

    progress_date: date


class IqraProgressUpdate(BaseModel):
    iqra_level: Optional[int] = Field(
        default=None,
        ge=1,
        le=6
    )

    page_number: Optional[int] = Field(
        default=None,
        gt=0
    )

    reading_quality: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=20
    )

    remarks: Optional[str] = Field(
        default=None,
        max_length=500
    )

    progress_date: Optional[date] = None


class IqraProgressResponse(BaseModel):
    id: int
    student_id: int
    iqra_level: int
    page_number: int
    reading_quality: str
    remarks: Optional[str]
    progress_date: date
    recorded_by: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class IqraProgressDeleteResponse(BaseModel):
    message: str
    deleted_progress_id: int
