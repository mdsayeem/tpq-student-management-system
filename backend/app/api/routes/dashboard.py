from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_parent
from app.database.dependencies import get_db
from app.models.attendance import Attendance
from app.models.iqra_progress import IqraProgress
from app.models.memorization import Memorization
from app.models.quran_progress import QuranProgress
from app.models.student import Student
from app.models.teacher_note import TeacherNote
from app.models.user import User
from app.schemas.dashboard import ParentDashboardResponse, StudentDashboardResponse

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


def get_current_role(current_user: User) -> str:
    """
    Return the current user's normalized role.
    """
    return current_user.role.strip().lower()


def get_student(student_id: int, db: Session) -> Student:
    """
    Find and return a student by ID.
    """
    student = db.query(Student).filter(Student.id == student_id).first()

    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    return student


def verify_student_access(current_user: User, student: Student) -> None:
    """
    Verify access to a student dashboard.
    Admins can access every student.
    Teachers can access only assigned students.
    Parents can access only their own children.
    """
    current_role = get_current_role(current_user)

    if current_role == "admin":
        return

    if current_role == "teacher" and student.teacher_id == current_user.id:
        return

    if current_role == "parent" and student.parent_id == current_user.id:
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access this student dashboard"
    )


def calculate_attendance_summary(student_id: int, db: Session) -> dict:
    """
    Calculate attendance counts and percentage for one student.
    """
    attendance_records = db.query(Attendance).filter(Attendance.student_id == student_id).all()
    total_records = len(attendance_records)

    present = sum(1 for record in attendance_records if record.status == "present")
    absent = sum(1 for record in attendance_records if record.status == "absent")
    late = sum(1 for record in attendance_records if record.status == "late")
    excused = sum(1 for record in attendance_records if record.status == "excused")

    if total_records == 0:
        attendance_percentage = 0.0
    else:
        attendance_percentage = round((present / total_records) * 100, 2)

    return {
        "total_records": total_records,
        "present": present,
        "absent": absent,
        "late": late,
        "excused": excused,
        "attendance_percentage": attendance_percentage
    }


def get_latest_iqra_progress(student_id: int, db: Session) -> IqraProgress | None:
    """
    Return the student's latest Iqra progress.
    """
    return (
        db.query(IqraProgress)
        .filter(IqraProgress.student_id == student_id)
        .order_by(IqraProgress.progress_date.desc(), IqraProgress.id.desc())
        .first()
    )


def get_latest_quran_progress(student_id: int, db: Session) -> QuranProgress | None:
    """
    Return the student's latest Quran progress.
    """
    return (
        db.query(QuranProgress)
        .filter(QuranProgress.student_id == student_id)
        .order_by(QuranProgress.progress_date.desc(), QuranProgress.id.desc())
        .first()
    )


def get_latest_memorization(student_id: int, db: Session) -> Memorization | None:
    """
    Return the student's latest memorization record.
    """
    return (
        db.query(Memorization)
        .filter(Memorization.student_id == student_id)
        .order_by(Memorization.progress_date.desc(), Memorization.id.desc())
        .first()
    )


def get_dashboard_teacher_notes(student_id: int, current_user: User, db: Session) -> list:
    """
    Return the five latest teacher notes.
    Parents receive only parent-visible notes.
    Administrators and assigned teachers receive both internal and parent-visible notes.
    """
    current_role = get_current_role(current_user)
    query = db.query(TeacherNote).filter(TeacherNote.student_id == student_id)

    if current_role == "parent":
        query = query.filter(TeacherNote.visibility == "parent_visible")

    notes = query.order_by(TeacherNote.note_date.desc(), TeacherNote.id.desc()).limit(5).all()
    return notes


def build_student_dashboard(student: Student, current_user: User, db: Session) -> dict:
    """
    Combine the student's profile, attendance, learning progress, memorization, and notes.
    """
    attendance_summary = calculate_attendance_summary(student_id=student.id, db=db)
    latest_iqra_progress = get_latest_iqra_progress(student_id=student.id, db=db)
    latest_quran_progress = get_latest_quran_progress(student_id=student.id, db=db)
    latest_memorization = get_latest_memorization(student_id=student.id, db=db)
    teacher_notes = get_dashboard_teacher_notes(student_id=student.id, current_user=current_user, db=db)

    return {
        "student": student,
        "attendance_summary": attendance_summary,
        "latest_iqra_progress": latest_iqra_progress,
        "latest_quran_progress": latest_quran_progress,
        "latest_memorization": latest_memorization,
        "teacher_notes": teacher_notes
    }


@router.get("/parent", response_model=ParentDashboardResponse)
def get_parent_dashboard(
    current_user: User = Depends(require_parent),
    db: Session = Depends(get_db)
):
    """
    Return dashboard information for every child assigned to the logged-in parent.
    """
    children = db.query(Student).filter(Student.parent_id == current_user.id).order_by(Student.id).all()

    child_dashboards = [
        build_student_dashboard(student=student, current_user=current_user, db=db)
        for student in children
    ]

    return {
        "parent_id": current_user.id,
        "parent_name": current_user.name,
        "total_children": len(children),
        "children": child_dashboards
    }


@router.get("/students/{student_id}", response_model=StudentDashboardResponse)
def get_student_dashboard(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return a combined dashboard for one student.
    Administrators can access every student.
    Teachers can access assigned students.
    Parents can access their own children.
    """
    student = get_student(student_id=student_id, db=db)
    verify_student_access(current_user=current_user, student=student)

    return build_student_dashboard(student=student, current_user=current_user, db=db)
