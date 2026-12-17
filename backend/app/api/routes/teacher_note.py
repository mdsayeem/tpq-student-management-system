from datetime import date

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_admin_or_teacher
from app.database.dependencies import get_db
from app.models.student import Student
from app.models.teacher_note import TeacherNote
from app.models.user import User
from app.schemas.teacher_note import TeacherNoteCreate
from app.schemas.teacher_note import TeacherNoteDeleteResponse
from app.schemas.teacher_note import TeacherNoteResponse
from app.schemas.teacher_note import TeacherNoteUpdate


router = APIRouter(
    prefix="/teacher-notes",
    tags=["Teacher Notes"]
)


VALID_NOTE_CATEGORIES = {
    "general",
    "behavior",
    "learning",
    "achievement",
    "concern"
}


VALID_VISIBILITY_VALUES = {
    "parent_visible",
    "internal"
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
                "A new note cannot be recorded "
                "for an inactive student"
            )
        )

    return student


def get_current_role(
    current_user: User
) -> str:
    """
    Return the current user's normalized role.
    """

    return (
        current_user.role
        .strip()
        .lower()
    )


def verify_student_access(
    current_user: User,
    student: Student
) -> None:
    """
    Verify access to the selected student.

    Admin:
        Can access every student.

    Teacher:
        Can access assigned students.

    Parent:
        Can access their own children.
    """

    current_role = get_current_role(
        current_user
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
            "teacher notes for this student"
        )
    )


def verify_teacher_assignment(
    current_user: User,
    student: Student
) -> None:
    """
    Verify permission to create, update, or delete notes.

    Admin:
        Can manage notes for every student.

    Teacher:
        Can manage notes only for assigned students.
    """

    current_role = get_current_role(
        current_user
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
            "Teachers can only manage notes "
            "for their assigned students"
        )
    )


def verify_note_visibility(
    current_user: User,
    teacher_note: TeacherNote
) -> None:
    """
    Prevent parents from viewing internal notes.

    Admins and authorized teachers can view both
    internal and parent-visible notes.
    """

    current_role = get_current_role(
        current_user
    )

    if (
        current_role == "parent"
        and teacher_note.visibility == "internal"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "This teacher note is not available "
                "to parents"
            )
        )


def normalize_category(
    category: str
) -> str:
    """
    Normalize and validate a note category.
    """

    normalized_category = (
        category
        .strip()
        .lower()
        .replace(" ", "_")
    )

    if normalized_category not in VALID_NOTE_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Category must be general, behavior, "
                "learning, achievement, or concern"
            )
        )

    return normalized_category


def normalize_visibility(
    visibility: str
) -> str:
    """
    Normalize and validate note visibility.
    """

    normalized_visibility = (
        visibility
        .strip()
        .lower()
        .replace(" ", "_")
    )

    if normalized_visibility not in VALID_VISIBILITY_VALUES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Visibility must be parent_visible "
                "or internal"
            )
        )

    return normalized_visibility


def normalize_note_text(
    note: str
) -> str:
    """
    Remove surrounding whitespace and ensure that
    the note contains meaningful text.
    """

    normalized_note = note.strip()

    if len(normalized_note) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Note must contain at least 3 characters"
            )
        )

    return normalized_note


@router.post(
    "",
    response_model=TeacherNoteResponse,
    status_code=status.HTTP_201_CREATED
)
def create_teacher_note(
    note_data: TeacherNoteCreate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Create a teacher note.

    Admins can create notes for any active student.

    Teachers can create notes only for their assigned
    active students.

    recorded_by is taken automatically from the JWT.
    """

    student = get_active_student(
        note_data.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    if note_data.note_date > date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Note date cannot be in the future"
        )

    normalized_category = normalize_category(
        note_data.category
    )

    normalized_visibility = normalize_visibility(
        note_data.visibility
    )

    normalized_note = normalize_note_text(
        note_data.note
    )

    new_note = TeacherNote(
        student_id=note_data.student_id,
        category=normalized_category,
        note=normalized_note,
        visibility=normalized_visibility,
        note_date=note_data.note_date,
        recorded_by=current_user.id
    )

    db.add(new_note)
    db.commit()
    db.refresh(new_note)

    return new_note


@router.get(
    "",
    response_model=list[TeacherNoteResponse]
)
def get_all_teacher_notes(
    student_id: int | None = Query(
        default=None,
        gt=0
    ),
    teacher_id: int | None = Query(
        default=None,
        gt=0
    ),
    category: str | None = None,
    visibility: str | None = None,
    note_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    search: str | None = Query(
        default=None,
        min_length=2
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return teacher notes according to role.

    Admin:
        Sees all notes.

    Teacher:
        Sees internal and parent-visible notes for
        assigned students.

    Parent:
        Sees only parent-visible notes for their
        own children.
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

    current_role = get_current_role(
        current_user
    )

    query = (
        db.query(TeacherNote)
        .join(
            Student,
            TeacherNote.student_id == Student.id
        )
    )

    if current_role == "teacher":
        query = query.filter(
            Student.teacher_id == current_user.id
        )

    elif current_role == "parent":
        query = query.filter(
            Student.parent_id == current_user.id,
            TeacherNote.visibility == "parent_visible"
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
            TeacherNote.student_id == student_id
        )

    if teacher_id is not None:
        if current_role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Only administrators can filter "
                    "teacher notes by recorder"
                )
            )

        query = query.filter(
            TeacherNote.recorded_by == teacher_id
        )

    if category is not None:
        normalized_category = normalize_category(
            category
        )

        query = query.filter(
            TeacherNote.category == normalized_category
        )

    if visibility is not None:
        normalized_visibility = normalize_visibility(
            visibility
        )

        if (
            current_role == "parent"
            and normalized_visibility == "internal"
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Parents cannot access internal "
                    "teacher notes"
                )
            )

        query = query.filter(
            TeacherNote.visibility
            == normalized_visibility
        )

    if note_date is not None:
        query = query.filter(
            TeacherNote.note_date == note_date
        )

    if start_date is not None:
        query = query.filter(
            TeacherNote.note_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            TeacherNote.note_date <= end_date
        )

    if search is not None:
        normalized_search = search.strip()

        query = query.filter(
            TeacherNote.note.ilike(
                f"%{normalized_search}%"
            )
        )

    notes = (
        query
        .order_by(
            TeacherNote.note_date.desc(),
            TeacherNote.id.desc()
        )
        .all()
    )

    return notes


@router.get(
    "/student/{student_id}",
    response_model=list[TeacherNoteResponse]
)
def get_student_teacher_notes(
    student_id: int,
    visibility: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return notes for an authorized student.

    Parents receive only parent-visible notes.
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

    current_role = get_current_role(
        current_user
    )

    query = (
        db.query(TeacherNote)
        .filter(
            TeacherNote.student_id == student_id
        )
    )

    if current_role == "parent":
        query = query.filter(
            TeacherNote.visibility == "parent_visible"
        )

    if visibility is not None:
        normalized_visibility = normalize_visibility(
            visibility
        )

        if (
            current_role == "parent"
            and normalized_visibility == "internal"
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Parents cannot access internal "
                    "teacher notes"
                )
            )

        query = query.filter(
            TeacherNote.visibility
            == normalized_visibility
        )

    if start_date is not None:
        query = query.filter(
            TeacherNote.note_date >= start_date
        )

    if end_date is not None:
        query = query.filter(
            TeacherNote.note_date <= end_date
        )

    notes = (
        query
        .order_by(
            TeacherNote.note_date.desc(),
            TeacherNote.id.desc()
        )
        .all()
    )

    return notes


@router.get(
    "/{note_id}",
    response_model=TeacherNoteResponse
)
def get_teacher_note_by_id(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return one teacher note when the current user can
    access its student and visibility level.
    """

    teacher_note = (
        db.query(TeacherNote)
        .filter(TeacherNote.id == note_id)
        .first()
    )

    if teacher_note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Teacher note not found"
        )

    student = get_student(
        teacher_note.student_id,
        db
    )

    verify_student_access(
        current_user,
        student
    )

    verify_note_visibility(
        current_user,
        teacher_note
    )

    return teacher_note


@router.put(
    "/{note_id}",
    response_model=TeacherNoteResponse
)
def update_teacher_note(
    note_id: int,
    note_data: TeacherNoteUpdate,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Update a teacher note.

    Admins can update every note.

    Teachers can update notes for assigned students.
    """

    teacher_note = (
        db.query(TeacherNote)
        .filter(TeacherNote.id == note_id)
        .first()
    )

    if teacher_note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Teacher note not found"
        )

    student = get_student(
        teacher_note.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    update_data = note_data.model_dump(
        exclude_unset=True
    )

    if "category" in update_data:
        update_data["category"] = normalize_category(
            update_data["category"]
        )

    if "note" in update_data:
        update_data["note"] = normalize_note_text(
            update_data["note"]
        )

    if "visibility" in update_data:
        update_data["visibility"] = (
            normalize_visibility(
                update_data["visibility"]
            )
        )

    if "note_date" in update_data:
        if update_data["note_date"] > date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Note date cannot be in the future"
            )

    for field_name, field_value in update_data.items():
        setattr(
            teacher_note,
            field_name,
            field_value
        )

    db.commit()
    db.refresh(teacher_note)

    return teacher_note


@router.delete(
    "/{note_id}",
    response_model=TeacherNoteDeleteResponse
)
def delete_teacher_note(
    note_id: int,
    current_user: User = Depends(
        require_admin_or_teacher
    ),
    db: Session = Depends(get_db)
):
    """
    Delete a teacher note.

    Admins can delete every note.

    Teachers can delete notes for assigned students.
    """

    teacher_note = (
        db.query(TeacherNote)
        .filter(TeacherNote.id == note_id)
        .first()
    )

    if teacher_note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Teacher note not found"
        )

    student = get_student(
        teacher_note.student_id,
        db
    )

    verify_teacher_assignment(
        current_user,
        student
    )

    db.delete(teacher_note)
    db.commit()

    return {
        "message": "Teacher note deleted successfully",
        "deleted_note_id": note_id
    }
