from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES
from app.core.security import create_access_token
from app.core.security import verify_password
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.auth import CurrentUserResponse
from app.schemas.auth import LoginRequest
from app.schemas.auth import TokenResponse


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


def authenticate_user(
    email: str,
    password: str,
    db: Session
) -> User:
    normalized_email = (
        email
        .strip()
        .lower()
    )

    user = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    password_is_valid = verify_password(
        password,
        user.password
    )

    if not password_is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    return user


def generate_token_response(
    user: User
) -> dict:
    access_token = create_access_token(
        subject=str(user.id),
        additional_claims={
            "role": user.role
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": (
            ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    }


@router.post(
    "/login",
    response_model=TokenResponse
)
def login_with_json(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    JSON login endpoint intended for the React frontend.
    """

    user = authenticate_user(
        email=str(login_data.email),
        password=login_data.password,
        db=db
    )

    return generate_token_response(user)


@router.post(
    "/token",
    response_model=TokenResponse
)
def login_for_swagger(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    OAuth2 form login endpoint used by Swagger Authorize.

    Enter the user's email in the username field.
    """

    user = authenticate_user(
        email=form_data.username,
        password=form_data.password,
        db=db
    )

    return generate_token_response(user)


@router.get(
    "/me",
    response_model=CurrentUserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user