from datetime import date

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_admin
from app.database.dependencies import get_db
from app.models.student import Student
from app.models.user import User
from app.schemas.student import StudentCreate
from app.schemas.student import StudentResponse
from app.schemas.student import StudentStatusResponse
from app.schemas.student import StudentStatusUpdate
from app.schemas.student import StudentUpdate


def validate_photo(photo_data: str | None) -> str | None:
    if not photo_data:
        return None
    if not photo_data.startswith(("data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")) or len(photo_data) > 750000:
        raise HTTPException(status_code=400, detail="Invalid or oversized photo")
    return photo_data

router = APIRouter(
    prefix="/students",
    tags=["Students"]
)


VALID_GENDERS = {
    "male",
    "female"
}


VALID_STUDENT_STATUSES = {
    "active",
    "inactive"
}


def validate_parent(
    parent_id: int,
    db: Session
) -> User:
    """
    Verify that the selected user exists
    and has the parent role.
    """

    parent = (
        db.query(User)
        .filter(User.id == parent_id)
        .first()
    )

    if parent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parent user not found"
        )

    if parent.role.strip().lower() != "parent":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "The selected user does not have "
                "the parent role"
            )
        )

    return parent


def validate_teacher(
    teacher_id: int,
    db: Session
) -> User:
    """
    Verify that the selected user exists
    and has the teacher role.
    """

    teacher = (
        db.query(User)
        .filter(User.id == teacher_id)
        .first()
    )

    if teacher is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Teacher user not found"
        )

    if teacher.role.strip().lower() != "teacher":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "The selected user does not have "
                "the teacher role"
            )
        )

    return teacher


def normalize_gender(
    gender: str
) -> str:
    """
    Normalize and validate student gender.
    """

    normalized_gender = (
        gender
        .strip()
        .lower()
    )

    if normalized_gender not in VALID_GENDERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gender must be male or female"
        )

    return normalized_gender


def normalize_student_status(
    student_status: str
) -> str:
    """
    Normalize and validate student status.
    """

    normalized_status = (
        student_status
        .strip()
        .lower()
    )

    if normalized_status not in VALID_STUDENT_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be active or inactive"
        )

    return normalized_status


def get_student_or_404(
    student_id: int,
    db: Session
) -> Student:
    """
    Return a student or raise a 404 error.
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


def can_access_student(
    current_user: User,
    student: Student
) -> bool:
    """
    Check whether the current user can view
    the selected student.
    """

    current_role = (
        current_user.role
        .strip()
        .lower()
    )

    if current_role == "admin":
        return True

    if current_role == "teacher":
        return student.teacher_id == current_user.id

    if current_role == "parent":
        return student.parent_id == current_user.id

    return False


@router.post(
    "",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_student(
    student_data: StudentCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Create a student.

    Only administrators can create students.
    """

    normalized_student_code = (
        student_data.student_code
        .strip()
        .upper()
    )

    existing_student = (
        db.query(Student)
        .filter(
            Student.student_code
            == normalized_student_code
        )
        .first()
    )

    if existing_student:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "A student with this student code "
                "already exists"
            )
        )

    if student_data.date_of_birth > date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Date of birth cannot be in the future"
            )
        )

    normalized_gender = normalize_gender(
        student_data.gender
    )

    normalized_status = normalize_student_status(
        student_data.status
    )

    validate_parent(
        student_data.parent_id,
        db
    )

    validate_teacher(
        student_data.teacher_id,
        db
    )

    new_student = Student(
        photo_data=validate_photo(student_data.photo_data),
        student_code=normalized_student_code,
        full_name=student_data.full_name.strip(),
        gender=normalized_gender,
        date_of_birth=student_data.date_of_birth,
        address=(
            student_data.address.strip()
            if student_data.address
            else None
        ),
        parent_id=student_data.parent_id,
        teacher_id=student_data.teacher_id,
        status=normalized_status
    )

    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return new_student


@router.get(
    "",
    response_model=list[StudentResponse]
)
def get_all_students(
    student_status: str | None = Query(
        default=None,
        alias="status"
    ),
    teacher_id: int | None = Query(
        default=None,
        gt=0
    ),
    parent_id: int | None = Query(
        default=None,
        gt=0
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return students according to the current role.

    Admins see all students.
    Teachers see assigned students.
    Parents see their children.
    """

    query = db.query(Student)

    current_role = (
        current_user.role
        .strip()
        .lower()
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

    if student_status is not None:
        normalized_status = normalize_student_status(
            student_status
        )

        query = query.filter(
            Student.status == normalized_status
        )

    if teacher_id is not None:
        if (
            current_role == "teacher"
            and teacher_id != current_user.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Teachers can only view their "
                    "assigned students"
                )
            )

        if current_role == "parent":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Parents cannot filter students "
                    "by teacher"
                )
            )

        query = query.filter(
            Student.teacher_id == teacher_id
        )

    if parent_id is not None:
        if (
            current_role == "parent"
            and parent_id != current_user.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Parents can only view their "
                    "own children"
                )
            )

        if current_role == "teacher":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Teachers cannot filter students "
                    "by parent"
                )
            )

        query = query.filter(
            Student.parent_id == parent_id
        )

    students = (
        query
        .order_by(Student.id)
        .all()
    )

    return students


@router.get(
    "/{student_id}",
    response_model=StudentResponse
)
def get_student_by_id(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return one student if the current user
    has permission to view the student.
    """

    student = get_student_or_404(
        student_id,
        db
    )

    if not can_access_student(
        current_user=current_user,
        student=student
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "You do not have permission "
                "to view this student"
            )
        )

    return student


@router.put(
    "/{student_id}",
    response_model=StudentResponse
)
def update_student(
    student_id: int,
    student_data: StudentUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Update student information.

    Only administrators can update students.

    The student's active or inactive status must be
    changed through the dedicated status endpoint.
    """

    student = get_student_or_404(
        student_id,
        db
    )

    update_data = student_data.model_dump(
        exclude_unset=True
    )

    if "student_code" in update_data:
        normalized_student_code = (
            update_data["student_code"]
            .strip()
            .upper()
        )

        student_with_same_code = (
            db.query(Student)
            .filter(
                Student.student_code
                == normalized_student_code,
                Student.id != student_id
            )
            .first()
        )

        if student_with_same_code:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Another student already uses "
                    "this student code"
                )
            )

        update_data["student_code"] = (
            normalized_student_code
        )

    if "full_name" in update_data:
        update_data["full_name"] = (
            update_data["full_name"]
            .strip()
        )

    if "gender" in update_data:
        update_data["gender"] = normalize_gender(
            update_data["gender"]
        )

    if "date_of_birth" in update_data:
        if update_data["date_of_birth"] > date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Date of birth cannot be "
                    "in the future"
                )
            )

    if "address" in update_data:
        update_data["address"] = (
            update_data["address"].strip()
            if update_data["address"]
            else None
        )

    if "parent_id" in update_data:
        validate_parent(
            update_data["parent_id"],
            db
        )

    if "teacher_id" in update_data:
        validate_teacher(
            update_data["teacher_id"],
            db
        )

    if "photo_data" in update_data:
        update_data["photo_data"] = validate_photo(update_data["photo_data"])
    for field_name, field_value in update_data.items():
        setattr(
            student,
            field_name,
            field_value
        )

    db.commit()
    db.refresh(student)

    return student


@router.patch(
    "/{student_id}/status",
    response_model=StudentStatusResponse
)
def update_student_status(
    student_id: int,
    status_data: StudentStatusUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Activate or deactivate a student.

    Only administrators can change student status.

    Deactivation preserves attendance, progress,
    memorization, and teacher-note history.
    """

    student = get_student_or_404(
        student_id,
        db
    )

    normalized_status = normalize_student_status(
        status_data.status
    )

    if student.status == normalized_status:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Student is already {normalized_status}"
            )
        )

    student.status = normalized_status

    db.commit()
    db.refresh(student)

    if normalized_status == "inactive":
        message = "Student deactivated successfully"
    else:
        message = "Student activated successfully"

    return {
        "message": message,
        "student": student
    }
