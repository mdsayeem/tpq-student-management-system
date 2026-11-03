from collections.abc import Callable

from fastapi import Depends
from fastapi import HTTPException
from fastapi import status

from app.api.dependencies.auth import get_current_user
from app.models.user import User


VALID_ROLES = {
    "admin",
    "teacher",
    "parent"
}


def require_roles(
    *allowed_roles: str
) -> Callable:
    """
    Create a reusable dependency that allows access only
    to users whose role is included in allowed_roles.

    Example:

        current_user: User = Depends(
            require_roles("admin", "teacher")
        )
    """

    normalized_allowed_roles = {
        role.strip().lower()
        for role in allowed_roles
    }

    invalid_roles = (
        normalized_allowed_roles - VALID_ROLES
    )

    if invalid_roles:
        invalid_roles_text = ", ".join(
            sorted(invalid_roles)
        )

        raise ValueError(
            "Invalid role configured in require_roles: "
            f"{invalid_roles_text}"
        )

    def role_checker(
        current_user: User = Depends(
            get_current_user
        )
    ) -> User:
        if current_user.must_change_password:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Password change is required"
            )

        current_role = (
            current_user.role
            .strip()
            .lower()
        )

        if current_role not in normalized_allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "You do not have permission "
                    "to perform this action"
                )
            )

        return current_user

    return role_checker


def require_admin(
    current_user: User = Depends(
        get_current_user
    )
) -> User:
    """
    Allow access only to administrators.
    """

    if current_user.must_change_password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Password change is required"
        )

    if current_user.role.strip().lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required"
        )

    return current_user


def require_teacher(
    current_user: User = Depends(
        get_current_user
    )
) -> User:
    """
    Allow access only to teachers.
    """

    if current_user.must_change_password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Password change is required"
        )

    if current_user.role.strip().lower() != "teacher":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Teacher access is required"
        )

    return current_user


def require_parent(
    current_user: User = Depends(
        get_current_user
    )
) -> User:
    """
    Allow access only to parents.
    """

    if current_user.must_change_password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Password change is required"
        )

    if current_user.role.strip().lower() != "parent":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Parent access is required"
        )

    return current_user


def require_admin_or_teacher(
    current_user: User = Depends(
        get_current_user
    )
) -> User:
    """
    Allow access to administrators and teachers.
    """

    allowed_roles = {
        "admin",
        "teacher"
    }

    current_role = (
        current_user.role
        .strip()
        .lower()
    )

    if current_role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Administrator or teacher access "
                "is required"
            )
        )

    return current_user


def require_authenticated_user(
    current_user: User = Depends(
        get_current_user
    )
) -> User:
    """
    Allow any authenticated user.

    This includes admins, teachers, and parents.
    """

    current_role = (
        current_user.role
        .strip()
        .lower()
    )

    if current_role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user account has an invalid role"
        )

    return current_user
