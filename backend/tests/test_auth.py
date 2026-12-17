from fastapi.testclient import TestClient

from app.models.user import User


def test_admin_can_login(
    client: TestClient,
    admin_user: User
):
    response = client.post(
        "/auth/login",
        json={
            "email": "admin@test.com",
            "password": "admin123"
        }
    )

    assert response.status_code == 200

    response_data = response.json()

    assert "access_token" in response_data
    assert response_data["token_type"] == "bearer"
    assert response_data["expires_in"] == 3600


def test_login_rejects_wrong_password(
    client: TestClient,
    admin_user: User
):
    response = client.post(
        "/auth/login",
        json={
            "email": "admin@test.com",
            "password": "wrong-password"
        }
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid email or password"
    }


def test_login_rejects_unknown_email(
    client: TestClient
):
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@test.com",
            "password": "password123"
        }
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid email or password"
    }


def test_auth_me_requires_token(
    client: TestClient
):
    response = client.get("/auth/me")

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Not authenticated"
    }


def test_auth_me_returns_admin(
    client: TestClient,
    admin_user: User,
    admin_headers: dict[str, str]
):
    response = client.get(
        "/auth/me",
        headers=admin_headers
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == admin_user.id
    assert response_data["name"] == (
        "Test Administrator"
    )
    assert response_data["email"] == (
        "admin@test.com"
    )
    assert response_data["role"] == "admin"


def test_auth_me_rejects_invalid_token(
    client: TestClient
):
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": (
                "Bearer invalid-token"
            )
        }
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": (
            "Could not validate "
            "authentication credentials"
        )
    }


def test_admin_can_get_all_users(
    client: TestClient,
    admin_user: User,
    teacher_user: User,
    admin_headers: dict[str, str]
):
    response = client.get(
        "/users",
        headers=admin_headers
    )

    assert response.status_code == 200

    users = response.json()

    assert len(users) == 2

    returned_emails = {
        user["email"]
        for user in users
    }

    assert "admin@test.com" in returned_emails
    assert "teacher@test.com" in returned_emails


def test_teacher_cannot_get_all_users(
    client: TestClient,
    teacher_user: User,
    teacher_headers: dict[str, str]
):
    response = client.get(
        "/users",
        headers=teacher_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator access is required"
        )
    }


def test_teacher_can_get_own_user_account(
    client: TestClient,
    teacher_user: User,
    teacher_headers: dict[str, str]
):
    response = client.get(
        f"/users/{teacher_user.id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == teacher_user.id
    assert response_data["role"] == "teacher"


def test_teacher_cannot_view_admin_account(
    client: TestClient,
    admin_user: User,
    teacher_user: User,
    teacher_headers: dict[str, str]
):
    response = client.get(
        f"/users/{admin_user.id}",
        headers=teacher_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "You can only view your own user account"
        )
    }
