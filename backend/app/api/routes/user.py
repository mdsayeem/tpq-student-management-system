from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_admin
from app.core.security import hash_password
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.user import UserCreate
from app.schemas.user import UserResponse


router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def create_user(
    user_data: UserCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Create a new admin, teacher, or parent account.

    Only an authenticated administrator can use
    this endpoint.
    """

    normalized_email = (
        str(user_data.email)
        .strip()
        .lower()
    )

    existing_user = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "A user with this email already exists"
            )
        )

    valid_roles = {
        "admin",
        "teacher",
        "parent"
    }

    normalized_role = (
        user_data.role
        .strip()
        .lower()
    )

    if normalized_role not in valid_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Role must be admin, teacher, or parent"
            )
        )

    new_user = User(
        name=user_data.name.strip(),
        email=normalized_email,
        password=hash_password(
            user_data.password
        ),
        role=normalized_role
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.get(
    "",
    response_model=list[UserResponse]
)
def get_all_users(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Return all user accounts.

    Only an authenticated administrator can use
    this endpoint.
    """

    users = (
        db.query(User)
        .order_by(User.id)
        .all()
    )

    return users


@router.get(
    "/{user_id}",
    response_model=UserResponse
)
def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return one user account.

    Administrators can view any user.

    Teachers and parents can view only their own
    user account.
    """

    requested_user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if requested_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    current_role = (
        current_user.role
        .strip()
        .lower()
    )

    is_admin = current_role == "admin"

    is_same_user = (
        current_user.id == requested_user.id
    )

    if not is_admin and not is_same_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "You can only view your own user account"
            )
        )

    return requested_user