from collections.abc import Generator

from sqlalchemy.orm import Session

from app.database.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """
    Create a database session for an API request
    and close it after the request finishes.
    """

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
