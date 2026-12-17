from datetime import date
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class MemorizationCreate(BaseModel):
    student_id: int = Field(
        gt=0
    )

    surah_name: str = Field(
        min_length=2,
        max_length=100
    )

    ayah_start: int = Field(
        gt=0
    )

    ayah_end: int = Field(
        gt=0
    )

    memorization_quality: str = Field(
        min_length=3,
        max_length=30
    )

    revision_status: str = Field(
        min_length=3,
        max_length=30
    )

    test_score: Optional[int] = Field(
        default=None,
        ge=0,
        le=100
    )

    remarks: Optional[str] = Field(
        default=None,
        max_length=500
    )

    progress_date: date


class MemorizationUpdate(BaseModel):
    surah_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    ayah_start: Optional[int] = Field(
        default=None,
        gt=0
    )

    ayah_end: Optional[int] = Field(
        default=None,
        gt=0
    )

    memorization_quality: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=30
    )

    revision_status: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=30
    )

    test_score: Optional[int] = Field(
        default=None,
        ge=0,
        le=100
    )

    remarks: Optional[str] = Field(
        default=None,
        max_length=500
    )

    progress_date: Optional[date] = None


class MemorizationResponse(BaseModel):
    id: int
    student_id: int
    surah_name: str
    ayah_start: int
    ayah_end: int
    memorization_quality: str
    revision_status: str
    test_score: Optional[int]
    remarks: Optional[str]
    progress_date: date
    recorded_by: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class MemorizationDeleteResponse(BaseModel):
    message: str
    deleted_memorization_id: int
