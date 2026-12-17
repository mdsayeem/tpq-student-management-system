from datetime import date

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_admin_or_teacher
from app.database.dependencies import get_db
from app.models.attendance import Attendance
from app.models.student import Student
from app.models.user import User
from app.schemas.attendance import AttendanceCreate
from app.schemas.attendance import AttendanceDeleteResponse
from app.schemas.attendance import AttendanceResponse
from app.schemas.attendance import AttendanceUpdate


router = APIRouter(
    prefix="/attendance",
    tags=["Attendance"]
)


VALID_ATTENDANCE_STATUSES = {
    "present",
    "absent",
    "late",
    "excused"
}


def get_student(
    student_id: int,
    db: Session
) -> Student:
    """
    Return a student by ID.
    """

    student = (
        db.query(Student)
        .filter(Student.id == student_id)
        .first()
    )

    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    return student


def get_active_student(
    student_id: int,
    db: Session
) -> Student:
    """
    Return a student and verify that the student
    is currently active.
    """

    student = get_student(
        student_id,
        db
    )

    if student.status.strip().lower() != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Attendance cannot be recorded "
                "for an inactive student"
            )
        )

    return student


def verify_student_access(
    current_user: User,
    student: Student
) -> None:
    """
    Verify read access to a student's attendance.

    Admin:
        Can access every student.

    Teacher:
        Can access assigned students.

    Parent:
        Can access their own children.
    """

    current_role = (
        current_user.role
        .strip()
        .lower()
    )

    if current_role == "admin":
        return

    if (
        current_role == "teacher"
        and student.teacher_id == current_user.id
    ):
        return

    if (
        current_role == "parent"
        and student.parent_id == current_user.id
    ):
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            "You do not have permission to access "
            "attendance for this student"
        )
    )


def verify_teacher_assignment(
    current_user: User,
    student: Student
) -> None:
    """
    Verify permission to create, update, or delete
    attendance.

    Admins can manage every student's attendance.

    Teachers can manage attendance only for students
    assigned to them.
    """

    current_role = (
        current_user.role
        .strip()
        .lower()
    )

    if current_role == "admin":
        return

    if (
        current_role == "teacher"
        and student.teacher_id == current_user.id
    ):
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            "Teachers can only manage attendance "
            "for their assigned students"
        )
    )


def normalize_attendance_status(
    attendance_status: str
) -> str:
    """
    Normalize and validate attendance status.
    """

    normalized_status = (
        attendance_status
        .strip()
        .lower()
    )

    if normalized_status not in VALID_ATTENDANCE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Attendance status must be present, "
                "absent, late, or excused"
            )
        )

    return normalized_status


@router.post(
    "",
    response_model=AttendanceResponse,
    status_code=status.HTTP_201_CREATED
)
def create_attendance(
    attendance_data: AttendanceCreate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Create an attendance record.

    Admins can record attendance for any active student.

    Teachers can record attendance only for assigned
    active students.

    recorded_by is automatically taken from the JWT.
    """

    student = get_active_student(
        attendance_data.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    if attendance_data.attendance_date > date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Attendance cannot be recorded "
                "for a future date"
            )
        )

    normalized_status = normalize_attendance_status(
        attendance_data.status
    )

    existing_attendance = (
        db.query(Attendance)
        .filter(
            Attendance.student_id
            == attendance_data.student_id,
            Attendance.attendance_date
            == attendance_data.attendance_date
        )
        .first()
    )

    if existing_attendance:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Attendance has already been recorded "
                "for this student on this date"
            )
        )

    new_attendance = Attendance(
        student_id=attendance_data.student_id,
        attendance_date=attendance_data.attendance_date,
        status=normalized_status,
        remarks=(
            attendance_data.remarks.strip()
            if attendance_data.remarks
            else None
        ),
        recorded_by=current_user.id
    )

    try:
        db.add(new_attendance)
        db.commit()
        db.refresh(new_attendance)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Attendance has already been recorded "
                "for this student on this date"
            )
        )

    return new_attendance


@router.get(
    "",
    response_model=list[AttendanceResponse]
)
def get_all_attendance(
    student_id: int | None = Query(
        default=None,
        gt=0
    ),
    teacher_id: int | None = Query(
        default=None,
        gt=0
    ),
    attendance_status: str | None = Query(
        default=None,
        alias="status"
    ),
    attendance_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return attendance according to logged-in role.

    Admin:
        Sees all attendance.

    Teacher:
        Sees attendance for assigned students.

    Parent:
        Sees attendance for their own children.
    """

    if (
        start_date is not None
        and end_date is not None
        and start_date > end_date
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start date cannot be after end date"
        )

    current_role = (
        current_user.role
        .strip()
        .lower()
    )

    query = (
        db.query(Attendance)
        .join(
            Student,
            Attendance.student_id == Student.id
        )
    )

    if current_role == "teacher":
        query = query.filter(
            Student.teacher_id == current_user.id
        )

    elif current_role == "parent":
        query = query.filter(
            Student.parent_id == current_user.id
        )

    elif current_role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user account has an invalid role"
        )

    if student_id is not None:
        student = get_student(
            student_id,
            db
        )

        verify_student_access(
            current_user,
            student
        )

        query = query.filter(
            Attendance.student_id == student_id
        )

    if teacher_id is not None:
        if current_role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Only administrators can filter "
                    "attendance by recorder"
                )
            )

        query = query.filter(
            Attendance.recorded_by == teacher_id
        )

    if attendance_status is not None:
        normalized_status = normalize_attendance_status(
            attendance_status
        )

        query = query.filter(
            Attendance.status == normalized_status
        )

    if attendance_date is not None:
        query = query.filter(
            Attendance.attendance_date
            == attendance_date
        )

    if start_date is not None:
        query = query.filter(
            Attendance.attendance_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            Attendance.attendance_date <= end_date
        )

    attendance_records = (
        query
        .order_by(
            Attendance.attendance_date.desc(),
            Attendance.id.desc()
        )
        .all()
    )

    return attendance_records


@router.get(
    "/student/{student_id}",
    response_model=list[AttendanceResponse]
)
def get_student_attendance(
    student_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return attendance history for one student.

    Access is based on the logged-in user's role
    and relationship to the student.
    """

    student = get_student(
        student_id,
        db
    )

    verify_student_access(
        current_user,
        student
    )

    if (
        start_date is not None
        and end_date is not None
        and start_date > end_date
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start date cannot be after end date"
        )

    query = (
        db.query(Attendance)
        .filter(
            Attendance.student_id == student_id
        )
    )

    if start_date is not None:
        query = query.filter(
            Attendance.attendance_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            Attendance.attendance_date <= end_date
        )

    records = (
        query
        .order_by(
            Attendance.attendance_date.desc(),
            Attendance.id.desc()
        )
        .all()
    )

    return records


@router.get(
    "/{attendance_id}",
    response_model=AttendanceResponse
)
def get_attendance_by_id(
    attendance_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return one attendance record if the current
    user can access the associated student.
    """

    attendance = (
        db.query(Attendance)
        .filter(Attendance.id == attendance_id)
        .first()
    )

    if attendance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance record not found"
        )

    student = get_student(
        attendance.student_id,
        db
    )

    verify_student_access(
        current_user,
        student
    )

    return attendance


@router.put(
    "/{attendance_id}",
    response_model=AttendanceResponse
)
def update_attendance(
    attendance_id: int,
    attendance_data: AttendanceUpdate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Update an attendance record.

    Admins can update every attendance record.

    Teachers can update attendance only for
    assigned students.
    """

    attendance = (
        db.query(Attendance)
        .filter(Attendance.id == attendance_id)
        .first()
    )

    if attendance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance record not found"
        )

    student = get_student(
        attendance.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    update_data = attendance_data.model_dump(
        exclude_unset=True
    )

    if "attendance_date" in update_data:
        new_date = update_data["attendance_date"]

        if new_date > date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Attendance cannot be recorded "
                    "for a future date"
                )
            )

        duplicate_attendance = (
            db.query(Attendance)
            .filter(
                Attendance.student_id
                == attendance.student_id,
                Attendance.attendance_date
                == new_date,
                Attendance.id != attendance_id
            )
            .first()
        )

        if duplicate_attendance:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Attendance has already been recorded "
                    "for this student on this date"
                )
            )

    if "status" in update_data:
        update_data["status"] = (
            normalize_attendance_status(
                update_data["status"]
            )
        )

    if "remarks" in update_data:
        update_data["remarks"] = (
            update_data["remarks"].strip()
            if update_data["remarks"]
            else None
        )

    for field_name, field_value in update_data.items():
        setattr(
            attendance,
            field_name,
            field_value
        )

    try:
        db.commit()
        db.refresh(attendance)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Attendance has already been recorded "
                "for this student on this date"
            )
        )

    return attendance


@router.delete(
    "/{attendance_id}",
    response_model=AttendanceDeleteResponse
)
def delete_attendance(
    attendance_id: int,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Delete an attendance record.

    Admins can delete every record.

    Teachers can delete records only for assigned
    students.
    """

    attendance = (
        db.query(Attendance)
        .filter(Attendance.id == attendance_id)
        .first()
    )

    if attendance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance record not found"
        )

    student = get_student(
        attendance.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    db.delete(attendance)
    db.commit()

    return {
        "message": (
            "Attendance record deleted successfully"
        ),
        "deleted_attendance_id": attendance_id
    }
