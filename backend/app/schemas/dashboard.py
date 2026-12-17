from datetime import date
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict


class DashboardStudent(BaseModel):
    id: int
    student_code: str
    full_name: str
    gender: str
    date_of_birth: date
    address: Optional[str]
    parent_id: int
    teacher_id: int
    status: str

    model_config = ConfigDict(
        from_attributes=True
    )


class AttendanceSummary(BaseModel):
    total_records: int
    present: int
    absent: int
    late: int
    excused: int
    attendance_percentage: float


class LatestIqraProgress(BaseModel):
    id: int
    iqra_level: int
    page_number: int
    reading_quality: str
    remarks: Optional[str]
    progress_date: date
    recorded_by: int

    model_config = ConfigDict(
        from_attributes=True
    )


class LatestQuranProgress(BaseModel):
    id: int
    surah_name: str
    ayah_start: int
    ayah_end: int
    reading_quality: str
    tajwid_score: Optional[int]
    remarks: Optional[str]
    progress_date: date
    recorded_by: int

    model_config = ConfigDict(
        from_attributes=True
    )


class LatestMemorization(BaseModel):
    id: int
    surah_name: str
    ayah_start: int
    ayah_end: int
    memorization_quality: str
    revision_status: str
    test_score: Optional[int]
    remarks: Optional[str]
    progress_date: date
    recorded_by: int

    model_config = ConfigDict(
        from_attributes=True
    )


class DashboardTeacherNote(BaseModel):
    id: int
    category: str
    note: str
    visibility: str
    note_date: date
    recorded_by: int
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class StudentDashboardResponse(BaseModel):
    student: DashboardStudent

    attendance_summary: AttendanceSummary

    latest_iqra_progress: Optional[
        LatestIqraProgress
    ]

    latest_quran_progress: Optional[
        LatestQuranProgress
    ]

    latest_memorization: Optional[
        LatestMemorization
    ]

    teacher_notes: list[
        DashboardTeacherNote
    ]


class ParentDashboardResponse(BaseModel):
    parent_id: int
    parent_name: str
    total_children: int
    children: list[StudentDashboardResponse]
