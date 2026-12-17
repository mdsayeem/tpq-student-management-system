from datetime import datetime

from sqlalchemy import Column
from sqlalchemy import Date
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import UniqueConstraint

from app.database.database import Base


class IqraProgress(Base):
    __tablename__ = "iqra_progress"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "progress_date",
            name="uq_iqra_student_progress_date"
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

    iqra_level = Column(
        Integer,
        nullable=False
    )

    page_number = Column(
        Integer,
        nullable=False
    )

    reading_quality = Column(
        String(20),
        nullable=False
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
