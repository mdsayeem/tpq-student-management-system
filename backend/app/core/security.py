from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES
from app.core.config import ALGORITHM
from app.core.config import SECRET_KEY


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Convert a plain-text password into a secure hash.
    """

    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    Verify a plain-text password against a stored hash.
    """

    return password_hash.verify(
        plain_password,
        hashed_password
    )


def create_access_token(
    subject: str,
    additional_claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None
) -> str:
    """
    Create a signed JWT access token.

    The subject normally contains the user's database ID.
    """

    now = datetime.now(timezone.utc)

    if expires_delta is None:
        expires_delta = timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

    expiration_time = now + expires_delta

    payload: dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": expiration_time
    }

    if additional_claims:
        payload.update(additional_claims)

    encoded_token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_token


def decode_access_token(
    token: str
) -> dict[str, Any]:
    """
    Validate and decode a JWT access token.

    PyJWT raises an exception if the token is invalid,
    modifiedd, malformed, or expired.
    """

    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

    return payload
