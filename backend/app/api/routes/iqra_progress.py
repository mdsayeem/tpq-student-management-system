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
from app.models.iqra_progress import IqraProgress
from app.models.student import Student
from app.models.user import User
from app.schemas.iqra_progress import IqraProgressCreate
from app.schemas.iqra_progress import IqraProgressDeleteResponse
from app.schemas.iqra_progress import IqraProgressResponse
from app.schemas.iqra_progress import IqraProgressUpdate


router = APIRouter(
    prefix="/iqra-progress",
    tags=["Iqra Progress"]
)


VALID_READING_QUALITIES = {
    "needs_practice",
    "fair",
    "good",
    "very_good",
    "excellent"
}


def get_student(
    student_id: int,
    db: Session
) -> Student:
    """
    Find and return a student by ID.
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
    Find a student and verify that the student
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
                "Iqra progress cannot be recorded "
                "for an inactive student"
            )
        )

    return student


def verify_student_access(
    current_user: User,
    student: Student
) -> None:
    """
    Verify read access to a student's Iqra progress.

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
            "Iqra progress for this student"
        )
    )


def verify_teacher_assignment(
    current_user: User,
    student: Student
) -> None:
    """
    Verify permission to create, update, or delete
    Iqra progress.

    Admin:
        Can manage progress for every student.

    Teacher:
        Can manage progress only for assigned students.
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
            "Teachers can only manage Iqra progress "
            "for their assigned students"
        )
    )


def normalize_reading_quality(
    reading_quality: str
) -> str:
    """
    Normalize and validate reading quality.
    """

    normalized_quality = (
        reading_quality
        .strip()
        .lower()
        .replace(" ", "_")
    )

    if normalized_quality not in VALID_READING_QUALITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Reading quality must be needs_practice, "
                "fair, good, very_good, or excellent"
            )
        )

    return normalized_quality


@router.post(
    "",
    response_model=IqraProgressResponse,
    status_code=status.HTTP_201_CREATED
)
def create_iqra_progress(
    progress_data: IqraProgressCreate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Create an Iqra progress record.

    Admins can create progress for any active student.

    Teachers can create progress only for their
    assigned active students.

    recorded_by is taken automatically from the JWT.
    """

    student = get_active_student(
        progress_data.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    if progress_data.progress_date > date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Progress date cannot be in the future"
        )

    normalized_quality = normalize_reading_quality(
        progress_data.reading_quality
    )

    existing_progress = (
        db.query(IqraProgress)
        .filter(
            IqraProgress.student_id
            == progress_data.student_id,
            IqraProgress.progress_date
            == progress_data.progress_date
        )
        .first()
    )

    if existing_progress:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Iqra progress has already been recorded "
                "for this student on this date"
            )
        )

    new_progress = IqraProgress(
        student_id=progress_data.student_id,
        iqra_level=progress_data.iqra_level,
        page_number=progress_data.page_number,
        reading_quality=normalized_quality,
        remarks=(
            progress_data.remarks.strip()
            if progress_data.remarks
            else None
        ),
        progress_date=progress_data.progress_date,
        recorded_by=current_user.id
    )

    try:
        db.add(new_progress)
        db.commit()
        db.refresh(new_progress)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Iqra progress has already been recorded "
                "for this student on this date"
            )
        )

    return new_progress


@router.get(
    "",
    response_model=list[IqraProgressResponse]
)
def get_all_iqra_progress(
    student_id: int | None = Query(
        default=None,
        gt=0
    ),
    teacher_id: int | None = Query(
        default=None,
        gt=0
    ),
    iqra_level: int | None = Query(
        default=None,
        ge=1,
        le=6
    ),
    reading_quality: str | None = None,
    progress_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return Iqra progress according to the user role.

    Admin:
        Sees all Iqra progress.

    Teacher:
        Sees progress for assigned students.

    Parent:
        Sees progress for their children.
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
        db.query(IqraProgress)
        .join(
            Student,
            IqraProgress.student_id == Student.id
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
            IqraProgress.student_id == student_id
        )

    if teacher_id is not None:
        if current_role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Only administrators can filter "
                    "Iqra progress by recorder"
                )
            )

        query = query.filter(
            IqraProgress.recorded_by == teacher_id
        )

    if iqra_level is not None:
        query = query.filter(
            IqraProgress.iqra_level == iqra_level
        )

    if reading_quality is not None:
        normalized_quality = normalize_reading_quality(
            reading_quality
        )

        query = query.filter(
            IqraProgress.reading_quality
            == normalized_quality
        )

    if progress_date is not None:
        query = query.filter(
            IqraProgress.progress_date
            == progress_date
        )

    if start_date is not None:
        query = query.filter(
            IqraProgress.progress_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            IqraProgress.progress_date <= end_date
        )

    progress_records = (
        query
        .order_by(
            IqraProgress.progress_date.desc(),
            IqraProgress.id.desc()
        )
        .all()
    )

    return progress_records


@router.get(
    "/student/{student_id}",
    response_model=list[IqraProgressResponse]
)
def get_student_iqra_progress(
    student_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return Iqra progress for one authorized student.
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
        db.query(IqraProgress)
        .filter(
            IqraProgress.student_id == student_id
        )
    )

    if start_date is not None:
        query = query.filter(
            IqraProgress.progress_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            IqraProgress.progress_date <= end_date
        )

    progress_records = (
        query
        .order_by(
            IqraProgress.progress_date.desc(),
            IqraProgress.id.desc()
        )
        .all()
    )

    return progress_records


@router.get(
    "/{progress_id}",
    response_model=IqraProgressResponse
)
def get_iqra_progress_by_id(
    progress_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return one Iqra progress record if the user can
    access the associated student.
    """

    progress = (
        db.query(IqraProgress)
        .filter(IqraProgress.id == progress_id)
        .first()
    )

    if progress is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Iqra progress record not found"
        )

    student = get_student(
        progress.student_id,
        db
    )

    verify_student_access(
        current_user,
        student
    )

    return progress


@router.put(
    "/{progress_id}",
    response_model=IqraProgressResponse
)
def update_iqra_progress(
    progress_id: int,
    progress_data: IqraProgressUpdate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Update Iqra progress.

    Admins can update every record.

    Teachers can update records only for their
    assigned students.
    """

    progress = (
        db.query(IqraProgress)
        .filter(IqraProgress.id == progress_id)
        .first()
    )

    if progress is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Iqra progress record not found"
        )

    student = get_student(
        progress.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    update_data = progress_data.model_dump(
        exclude_unset=True
    )

    if "progress_date" in update_data:
        new_date = update_data["progress_date"]

        if new_date > date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Progress date cannot be in the future"
                )
            )

        duplicate_progress = (
            db.query(IqraProgress)
            .filter(
                IqraProgress.student_id
                == progress.student_id,
                IqraProgress.progress_date == new_date,
                IqraProgress.id != progress_id
            )
            .first()
        )

        if duplicate_progress:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Iqra progress has already been "
                    "recorded for this student on this date"
                )
            )

    if "reading_quality" in update_data:
        update_data["reading_quality"] = (
            normalize_reading_quality(
                update_data["reading_quality"]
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
            progress,
            field_name,
            field_value
        )

    try:
        db.commit()
        db.refresh(progress)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Iqra progress has already been recorded "
                "for this student on this date"
            )
        )

    return progress


@router.delete(
    "/{progress_id}",
    response_model=IqraProgressDeleteResponse
)
def delete_iqra_progress(
    progress_id: int,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Delete Iqra progress.

    Admins can delete every record.

    Teachers can delete records only for their
    assigned students.
    """

    progress = (
        db.query(IqraProgress)
        .filter(IqraProgress.id == progress_id)
        .first()
    )

    if progress is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Iqra progress record not found"
        )

    student = get_student(
        progress.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    db.delete(progress)
    db.commit()

    return {
        "message": "Iqra progress deleted successfully",
        "deleted_progress_id": progress_id
    }
