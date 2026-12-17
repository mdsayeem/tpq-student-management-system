from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.database.database import Base
from app.database.dependencies import get_db
from app.main import app
from app.models.attendance import Attendance
from app.models.iqra_progress import IqraProgress
from app.models.memorization import Memorization
from app.models.quran_progress import QuranProgress
from app.models.student import Student
from app.models.teacher_note import TeacherNote
from app.models.user import User


TEST_DATABASE_URL = "sqlite://"


test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={
        "check_same_thread": False
    },
    poolclass=StaticPool
)


TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


@pytest.fixture
def db_session():
    """
    Create a clean in-memory database before each test.

    All tables and data are removed after the test.
    The real tpq.db database is never used.
    """

    Base.metadata.create_all(
        bind=test_engine
    )

    db = TestingSessionLocal()

    try:
        yield db

    finally:
        db.close()

        Base.metadata.drop_all(
            bind=test_engine
        )


@pytest.fixture
def client(
    db_session: Session
):
    """
    Replace the application's normal database
    dependency with the in-memory test database.
    """

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = (
        override_get_db
    )

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def admin_user(
    db_session: Session
) -> User:
    """
    Create an administrator in the test database.
    """

    user = User(
        name="Test Administrator",
        email="admin@test.com",
        password=hash_password(
            "admin123"
        ),
        role="admin"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def teacher_user(
    db_session: Session
) -> User:
    """
    Create the first teacher in the test database.
    """

    user = User(
        name="Test Teacher",
        email="teacher@test.com",
        password=hash_password(
            "teacher123"
        ),
        role="teacher"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def second_teacher_user(
    db_session: Session
) -> User:
    """
    Create a second teacher for assignment-security
    tests.
    """

    user = User(
        name="Second Test Teacher",
        email="teacher2@test.com",
        password=hash_password(
            "teacher123"
        ),
        role="teacher"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def parent_user(
    db_session: Session
) -> User:
    """
    Create the first parent in the test database.
    """

    user = User(
        name="Test Parent",
        email="parent@test.com",
        password=hash_password(
            "parent123"
        ),
        role="parent"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def second_parent_user(
    db_session: Session
) -> User:
    """
    Create a second parent for child-access tests.
    """

    user = User(
        name="Second Test Parent",
        email="parent2@test.com",
        password=hash_password(
            "parent123"
        ),
        role="parent"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def assigned_student(
    db_session: Session,
    teacher_user: User,
    parent_user: User
) -> Student:
    """
    Create a student assigned to the first teacher
    and first parent.
    """

    student = Student(
        student_code="TPQ001",
        full_name="Assigned Test Student",
        gender="male",
        date_of_birth=date(
            2015,
            5,
            10
        ),
        address="Test Address One",
        parent_id=parent_user.id,
        teacher_id=teacher_user.id,
        status="active"
    )

    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)

    return student


@pytest.fixture
def other_student(
    db_session: Session,
    second_teacher_user: User,
    second_parent_user: User
) -> Student:
    """
    Create a student assigned to the second teacher
    and second parent.
    """

    student = Student(
        student_code="TPQ002",
        full_name="Other Test Student",
        gender="female",
        date_of_birth=date(
            2016,
            3,
            15
        ),
        address="Test Address Two",
        parent_id=second_parent_user.id,
        teacher_id=second_teacher_user.id,
        status="active"
    )

    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)

    return student


def get_access_token(
    client: TestClient,
    email: str,
    password: str
) -> str:
    """
    Log in and return an access token.
    """

    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 200

    response_data = response.json()

    return response_data["access_token"]


@pytest.fixture
def admin_headers(
    client: TestClient,
    admin_user: User
) -> dict[str, str]:
    """
    Return administrator authorization headers.
    """

    token = get_access_token(
        client=client,
        email="admin@test.com",
        password="admin123"
    )

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def teacher_headers(
    client: TestClient,
    teacher_user: User
) -> dict[str, str]:
    """
    Return first-teacher authorization headers.
    """

    token = get_access_token(
        client=client,
        email="teacher@test.com",
        password="teacher123"
    )

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def second_teacher_headers(
    client: TestClient,
    second_teacher_user: User
) -> dict[str, str]:
    """
    Return second-teacher authorization headers.
    """

    token = get_access_token(
        client=client,
        email="teacher2@test.com",
        password="teacher123"
    )

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def parent_headers(
    client: TestClient,
    parent_user: User
) -> dict[str, str]:
    """
    Return first-parent authorization headers.
    """

    token = get_access_token(
        client=client,
        email="parent@test.com",
        password="parent123"
    )

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def second_parent_headers(
    client: TestClient,
    second_parent_user: User
) -> dict[str, str]:
    """
    Return second-parent authorization headers.
    """

    token = get_access_token(
        client=client,
        email="parent2@test.com",
        password="parent123"
    )

    return {
        "Authorization": f"Bearer {token}"
    }
