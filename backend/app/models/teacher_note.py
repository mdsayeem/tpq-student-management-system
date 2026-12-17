from datetime import datetime

from sqlalchemy import Column
from sqlalchemy import Date
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text

from app.database.database import Base


class TeacherNote(Base):
    __tablename__ = "teacher_notes"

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

    category = Column(
        String(30),
        nullable=False,
        index=True
    )

    note = Column(
        Text,
        nullable=False
    )

    visibility = Column(
        String(30),
        nullable=False,
        default="parent_visible",
        index=True
    )

    note_date = Column(
        Date,
        nullable=False,
        index=True
    )

    recorded_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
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
