from datetime import datetime

from sqlalchemy import Column
from sqlalchemy import Date
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import UniqueConstraint

from app.database.database import Base


class QuranProgress(Base):
    __tablename__ = "quran_progress"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "progress_date",
            name="uq_quran_student_progress_date"
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    student_id = Column(
        Integer,
        ForeignKey("students.id"),
        nullable=False,
        index=True
    )

    surah_name = Column(
        String(100),
        nullable=False
    )

    ayah_start = Column(
        Integer,
        nullable=False
    )

    ayah_end = Column(
        Integer,
        nullable=False
    )

    reading_quality = Column(
        String(20),
        nullable=False
    )

    tajwid_score = Column(
        Integer,
        nullable=True
    )

    remarks = Column(
        String(500),
        nullable=True
    )

    progress_date = Column(
        Date,
        nullable=False,
        index=True
    )

    recorded_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )
