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
from app.models.quran_progress import QuranProgress
from app.models.student import Student
from app.models.user import User
from app.schemas.quran_progress import QuranProgressCreate
from app.schemas.quran_progress import QuranProgressDeleteResponse
from app.schemas.quran_progress import QuranProgressResponse
from app.schemas.quran_progress import QuranProgressUpdate


router = APIRouter(
    prefix="/quran-progress",
    tags=["Quran Progress"]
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
    student = get_student(
        student_id,
        db
    )

    if student.status.strip().lower() != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Progress cannot be recorded "
                "for an inactive student"
            )
        )

    return student


def verify_student_access(
    current_user: User,
    student: Student
) -> None:
    """
    Verify that the current user can access
    the selected student.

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
            "Quran progress for this student"
        )
    )


def verify_teacher_assignment(
    current_user: User,
    student: Student
) -> None:
    """
    Admins can manage progress for every student.

    Teachers can manage progress only for students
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
            "Teachers can only manage Quran progress "
            "for their assigned students"
        )
    )


def normalize_reading_quality(
    reading_quality: str
) -> str:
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


def validate_ayah_range(
    ayah_start: int,
    ayah_end: int
) -> None:
    if ayah_end < ayah_start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Ayah end cannot be less than ayah start"
            )
        )


@router.post(
    "",
    response_model=QuranProgressResponse,
    status_code=status.HTTP_201_CREATED
)
def create_quran_progress(
    progress_data: QuranProgressCreate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Create Quran progress.

    Admins can create progress for any active student.

    Teachers can create progress only for assigned
    active students.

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

    validate_ayah_range(
        progress_data.ayah_start,
        progress_data.ayah_end
    )

    normalized_quality = normalize_reading_quality(
        progress_data.reading_quality
    )

    existing_progress = (
        db.query(QuranProgress)
        .filter(
            QuranProgress.student_id
            == progress_data.student_id,
            QuranProgress.progress_date
            == progress_data.progress_date
        )
        .first()
    )

    if existing_progress:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Quran progress has already been recorded "
                "for this student on this date"
            )
        )

    new_progress = QuranProgress(
        student_id=progress_data.student_id,
        surah_name=progress_data.surah_name.strip(),
        ayah_start=progress_data.ayah_start,
        ayah_end=progress_data.ayah_end,
        reading_quality=normalized_quality,
        tajwid_score=progress_data.tajwid_score,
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
                "Quran progress has already been recorded "
                "for this student on this date"
            )
        )

    return new_progress


@router.get(
    "",
    response_model=list[QuranProgressResponse]
)
def get_all_quran_progress(
    student_id: int | None = Query(
        default=None,
        gt=0
    ),
    teacher_id: int | None = Query(
        default=None,
        gt=0
    ),
    surah_name: str | None = None,
    reading_quality: str | None = None,
    progress_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return Quran progress according to user role.

    Admin:
        Sees all progress.

    Teacher:
        Sees progress for assigned students.

    Parent:
        Sees progress for their own children.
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
        db.query(QuranProgress)
        .join(
            Student,
            QuranProgress.student_id == Student.id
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
            QuranProgress.student_id == student_id
        )

    if teacher_id is not None:
        if current_role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Only administrators can filter "
                    "Quran progress by teacher"
                )
            )

        query = query.filter(
            QuranProgress.recorded_by == teacher_id
        )

    if surah_name is not None:
        query = query.filter(
            QuranProgress.surah_name.ilike(
                f"%{surah_name.strip()}%"
            )
        )

    if reading_quality is not None:
        normalized_quality = normalize_reading_quality(
            reading_quality
        )

        query = query.filter(
            QuranProgress.reading_quality
            == normalized_quality
        )

    if progress_date is not None:
        query = query.filter(
            QuranProgress.progress_date == progress_date
        )

    if start_date is not None:
        query = query.filter(
            QuranProgress.progress_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            QuranProgress.progress_date <= end_date
        )

    progress_records = (
        query
        .order_by(
            QuranProgress.progress_date.desc(),
            QuranProgress.id.desc()
        )
        .all()
    )

    return progress_records


@router.get(
    "/student/{student_id}",
    response_model=list[QuranProgressResponse]
)
def get_student_quran_progress(
    student_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return Quran progress for one authorized student.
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
        db.query(QuranProgress)
        .filter(
            QuranProgress.student_id == student_id
        )
    )

    if start_date is not None:
        query = query.filter(
            QuranProgress.progress_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            QuranProgress.progress_date <= end_date
        )

    progress_records = (
        query
        .order_by(
            QuranProgress.progress_date.desc(),
            QuranProgress.id.desc()
        )
        .all()
    )

    return progress_records


@router.get(
    "/{progress_id}",
    response_model=QuranProgressResponse
)
def get_quran_progress_by_id(
    progress_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return one Quran progress record if the current
    user can access its student.
    """

    progress = (
        db.query(QuranProgress)
        .filter(QuranProgress.id == progress_id)
        .first()
    )

    if progress is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quran progress record not found"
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
    response_model=QuranProgressResponse
)
def update_quran_progress(
    progress_id: int,
    progress_data: QuranProgressUpdate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Update Quran progress.

    Teachers can update records only for assigned
    students.

    Admins can update every record.
    """

    progress = (
        db.query(QuranProgress)
        .filter(QuranProgress.id == progress_id)
        .first()
    )

    if progress is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quran progress record not found"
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

    final_ayah_start = update_data.get(
        "ayah_start",
        progress.ayah_start
    )

    final_ayah_end = update_data.get(
        "ayah_end",
        progress.ayah_end
    )

    validate_ayah_range(
        final_ayah_start,
        final_ayah_end
    )

    if "progress_date" in update_data:
        new_date = update_data["progress_date"]

        if new_date > date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Progress date cannot be in the future"
            )

        duplicate_progress = (
            db.query(QuranProgress)
            .filter(
                QuranProgress.student_id
                == progress.student_id,
                QuranProgress.progress_date == new_date,
                QuranProgress.id != progress_id
            )
            .first()
        )

        if duplicate_progress:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Quran progress has already been "
                    "recorded for this student on this date"
                )
            )

    if "surah_name" in update_data:
        update_data["surah_name"] = (
            update_data["surah_name"].strip()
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
                "Quran progress has already been recorded "
                "for this student on this date"
            )
        )

    return progress


@router.delete(
    "/{progress_id}",
    response_model=QuranProgressDeleteResponse
)
def delete_quran_progress(
    progress_id: int,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Delete Quran progress.

    Teachers can delete records only for assigned
    students.

    Admins can delete every record.
    """

    progress = (
        db.query(QuranProgress)
        .filter(QuranProgress.id == progress_id)
        .first()
    )

    if progress is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quran progress record not found"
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
        "message": "Quran progress deleted successfully",
        "deleted_progress_id": progress_id
    }
