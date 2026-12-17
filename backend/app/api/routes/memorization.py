from datetime import date

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_admin_or_teacher
from app.database.dependencies import get_db
from app.models.memorization import Memorization
from app.models.student import Student
from app.models.user import User
from app.schemas.memorization import MemorizationCreate
from app.schemas.memorization import MemorizationDeleteResponse
from app.schemas.memorization import MemorizationResponse
from app.schemas.memorization import MemorizationUpdate


router = APIRouter(
    prefix="/memorization",
    tags=["Memorization"]
)


VALID_MEMORIZATION_QUALITIES = {
    "needs_practice",
    "fair",
    "good",
    "very_good",
    "excellent"
}


VALID_REVISION_STATUSES = {
    "new",
    "in_progress",
    "needs_revision",
    "revised",
    "mastered"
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
                "Memorization progress cannot be recorded "
                "for an inactive student"
            )
        )

    return student


def verify_student_access(
    current_user: User,
    student: Student
) -> None:
    """
    Verify read access to memorization records.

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
            "memorization records for this student"
        )
    )


def verify_teacher_assignment(
    current_user: User,
    student: Student
) -> None:
    """
    Verify permission to create, update, or delete
    memorization records.

    Admin:
        Can manage memorization for every student.

    Teacher:
        Can manage memorization only for assigned students.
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
            "Teachers can only manage memorization "
            "for their assigned students"
        )
    )


def normalize_memorization_quality(
    memorization_quality: str
) -> str:
    """
    Normalize and validate memorization quality.
    """

    normalized_quality = (
        memorization_quality
        .strip()
        .lower()
        .replace(" ", "_")
    )

    if (
        normalized_quality
        not in VALID_MEMORIZATION_QUALITIES
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Memorization quality must be "
                "needs_practice, fair, good, "
                "very_good, or excellent"
            )
        )

    return normalized_quality


def normalize_revision_status(
    revision_status: str
) -> str:
    """
    Normalize and validate revision status.
    """

    normalized_status = (
        revision_status
        .strip()
        .lower()
        .replace(" ", "_")
    )

    if normalized_status not in VALID_REVISION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Revision status must be new, "
                "in_progress, needs_revision, "
                "revised, or mastered"
            )
        )

    return normalized_status


def validate_ayah_range(
    ayah_start: int,
    ayah_end: int
) -> None:
    """
    Ensure that the ending ayah is not lower
    than the starting ayah.
    """

    if ayah_end < ayah_start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Ayah end cannot be less than ayah start"
            )
        )


def find_duplicate_memorization(
    student_id: int,
    surah_name: str,
    progress_date: date,
    db: Session,
    excluded_id: int | None = None
) -> Memorization | None:
    """
    Find another record for the same student,
    surah, and date.

    Surah comparison is case-insensitive.
    """

    query = (
        db.query(Memorization)
        .filter(
            Memorization.student_id == student_id,
            Memorization.progress_date == progress_date,
            func.lower(Memorization.surah_name)
            == surah_name.strip().lower()
        )
    )

    if excluded_id is not None:
        query = query.filter(
            Memorization.id != excluded_id
        )

    return query.first()


@router.post(
    "",
    response_model=MemorizationResponse,
    status_code=status.HTTP_201_CREATED
)
def create_memorization(
    memorization_data: MemorizationCreate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Create a memorization record.

    Admins can create records for any active student.

    Teachers can create records only for their
    assigned active students.

    recorded_by is taken automatically from the JWT.
    """

    student = get_active_student(
        memorization_data.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    if memorization_data.progress_date > date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Memorization progress date "
                "cannot be in the future"
            )
        )

    validate_ayah_range(
        memorization_data.ayah_start,
        memorization_data.ayah_end
    )

    normalized_quality = (
        normalize_memorization_quality(
            memorization_data.memorization_quality
        )
    )

    normalized_revision_status = (
        normalize_revision_status(
            memorization_data.revision_status
        )
    )

    normalized_surah_name = (
        memorization_data.surah_name.strip()
    )

    duplicate_record = find_duplicate_memorization(
        student_id=memorization_data.student_id,
        surah_name=normalized_surah_name,
        progress_date=memorization_data.progress_date,
        db=db
    )

    if duplicate_record:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Memorization progress for this surah "
                "has already been recorded for this "
                "student on this date"
            )
        )

    new_memorization = Memorization(
        student_id=memorization_data.student_id,
        surah_name=normalized_surah_name,
        ayah_start=memorization_data.ayah_start,
        ayah_end=memorization_data.ayah_end,
        memorization_quality=normalized_quality,
        revision_status=normalized_revision_status,
        test_score=memorization_data.test_score,
        remarks=(
            memorization_data.remarks.strip()
            if memorization_data.remarks
            else None
        ),
        progress_date=memorization_data.progress_date,
        recorded_by=current_user.id
    )

    try:
        db.add(new_memorization)
        db.commit()
        db.refresh(new_memorization)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Memorization progress for this surah "
                "has already been recorded for this "
                "student on this date"
            )
        )

    return new_memorization


@router.get(
    "",
    response_model=list[MemorizationResponse]
)
def get_all_memorization(
    student_id: int | None = Query(
        default=None,
        gt=0
    ),
    teacher_id: int | None = Query(
        default=None,
        gt=0
    ),
    surah_name: str | None = None,
    memorization_quality: str | None = None,
    revision_status: str | None = None,
    progress_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    minimum_score: int | None = Query(
        default=None,
        ge=0,
        le=100
    ),
    maximum_score: int | None = Query(
        default=None,
        ge=0,
        le=100
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return memorization records according to role.

    Admin:
        Sees all records.

    Teacher:
        Sees records for assigned students.

    Parent:
        Sees records for their children.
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

    if (
        minimum_score is not None
        and maximum_score is not None
        and minimum_score > maximum_score
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Minimum score cannot be greater "
                "than maximum score"
            )
        )

    current_role = (
        current_user.role
        .strip()
        .lower()
    )

    query = (
        db.query(Memorization)
        .join(
            Student,
            Memorization.student_id == Student.id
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
            Memorization.student_id == student_id
        )

    if teacher_id is not None:
        if current_role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Only administrators can filter "
                    "memorization by recorder"
                )
            )

        query = query.filter(
            Memorization.recorded_by == teacher_id
        )

    if surah_name is not None:
        query = query.filter(
            Memorization.surah_name.ilike(
                f"%{surah_name.strip()}%"
            )
        )

    if memorization_quality is not None:
        normalized_quality = (
            normalize_memorization_quality(
                memorization_quality
            )
        )

        query = query.filter(
            Memorization.memorization_quality
            == normalized_quality
        )

    if revision_status is not None:
        normalized_revision_status = (
            normalize_revision_status(
                revision_status
            )
        )

        query = query.filter(
            Memorization.revision_status
            == normalized_revision_status
        )

    if progress_date is not None:
        query = query.filter(
            Memorization.progress_date
            == progress_date
        )

    if start_date is not None:
        query = query.filter(
            Memorization.progress_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            Memorization.progress_date <= end_date
        )

    if minimum_score is not None:
        query = query.filter(
            Memorization.test_score >= minimum_score
        )

    if maximum_score is not None:
        query = query.filter(
            Memorization.test_score <= maximum_score
        )

    records = (
        query
        .order_by(
            Memorization.progress_date.desc(),
            Memorization.id.desc()
        )
        .all()
    )

    return records


@router.get(
    "/student/{student_id}",
    response_model=list[MemorizationResponse]
)
def get_student_memorization(
    student_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return memorization history for an authorized
    student.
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
        db.query(Memorization)
        .filter(
            Memorization.student_id == student_id
        )
    )

    if start_date is not None:
        query = query.filter(
            Memorization.progress_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            Memorization.progress_date <= end_date
        )

    records = (
        query
        .order_by(
            Memorization.progress_date.desc(),
            Memorization.id.desc()
        )
        .all()
    )

    return records


@router.get(
    "/{memorization_id}",
    response_model=MemorizationResponse
)
def get_memorization_by_id(
    memorization_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return one memorization record if the current
    user can access the associated student.
    """

    memorization = (
        db.query(Memorization)
        .filter(
            Memorization.id == memorization_id
        )
        .first()
    )

    if memorization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memorization record not found"
        )

    student = get_student(
        memorization.student_id,
        db
    )

    verify_student_access(
        current_user,
        student
    )

    return memorization


@router.put(
    "/{memorization_id}",
    response_model=MemorizationResponse
)
def update_memorization(
    memorization_id: int,
    memorization_data: MemorizationUpdate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Update a memorization record.

    Admins can update every record.

    Teachers can update records only for their
    assigned students.
    """

    memorization = (
        db.query(Memorization)
        .filter(
            Memorization.id == memorization_id
        )
        .first()
    )

    if memorization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memorization record not found"
        )

    student = get_student(
        memorization.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    update_data = memorization_data.model_dump(
        exclude_unset=True
    )

    final_ayah_start = update_data.get(
        "ayah_start",
        memorization.ayah_start
    )

    final_ayah_end = update_data.get(
        "ayah_end",
        memorization.ayah_end
    )

    validate_ayah_range(
        final_ayah_start,
        final_ayah_end
    )

    if "surah_name" in update_data:
        update_data["surah_name"] = (
            update_data["surah_name"].strip()
        )

    final_surah_name = update_data.get(
        "surah_name",
        memorization.surah_name
    )

    final_progress_date = update_data.get(
        "progress_date",
        memorization.progress_date
    )

    if final_progress_date > date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Memorization progress date "
                "cannot be in the future"
            )
        )

    duplicate_record = find_duplicate_memorization(
        student_id=memorization.student_id,
        surah_name=final_surah_name,
        progress_date=final_progress_date,
        db=db,
        excluded_id=memorization_id
    )

    if duplicate_record:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Memorization progress for this surah "
                "has already been recorded for this "
                "student on this date"
            )
        )

    if "memorization_quality" in update_data:
        update_data["memorization_quality"] = (
            normalize_memorization_quality(
                update_data["memorization_quality"]
            )
        )

    if "revision_status" in update_data:
        update_data["revision_status"] = (
            normalize_revision_status(
                update_data["revision_status"]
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
            memorization,
            field_name,
            field_value
        )

    try:
        db.commit()
        db.refresh(memorization)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Memorization progress for this surah "
                "has already been recorded for this "
                "student on this date"
            )
        )

    return memorization


@router.delete(
    "/{memorization_id}",
    response_model=MemorizationDeleteResponse
)
def delete_memorization(
    memorization_id: int,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Delete a memorization record.

    Admins can delete every record.

    Teachers can delete records only for their
    assigned students.
    """

    memorization = (
        db.query(Memorization)
        .filter(
            Memorization.id == memorization_id
        )
        .first()
    )

    if memorization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memorization record not found"
        )

    student = get_student(
        memorization.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    db.delete(memorization)
    db.commit()

    return {
        "message": (
            "Memorization record deleted successfully"
        ),
        "deleted_memorization_id": memorization_id
    }
