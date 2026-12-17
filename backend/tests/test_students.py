from datetime import date
from datetime import timedelta

from fastapi.testclient import TestClient

from app.models.student import Student
from app.models.user import User


def test_admin_can_create_student(
    client: TestClient,
    admin_user: User,
    teacher_user: User,
    parent_user: User,
    admin_headers: dict[str, str]
):
    response = client.post(
        "/students",
        headers=admin_headers,
        json={
            "student_code": "TPQ100",
            "full_name": "New Test Student",
            "gender": "male",
            "date_of_birth": "2015-05-10",
            "address": "New Test Address",
            "parent_id": parent_user.id,
            "teacher_id": teacher_user.id,
            "status": "active"
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["student_code"] == "TPQ100"
    assert response_data["full_name"] == (
        "New Test Student"
    )
    assert response_data["parent_id"] == parent_user.id
    assert response_data["teacher_id"] == teacher_user.id
    assert response_data["status"] == "active"


def test_teacher_cannot_create_student(
    client: TestClient,
    teacher_user: User,
    parent_user: User,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/students",
        headers=teacher_headers,
        json={
            "student_code": "TPQ101",
            "full_name": "Unauthorized Student",
            "gender": "male",
            "date_of_birth": "2015-05-10",
            "address": "Test Address",
            "parent_id": parent_user.id,
            "teacher_id": teacher_user.id,
            "status": "active"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Administrator access is required"
    }


def test_parent_cannot_create_student(
    client: TestClient,
    teacher_user: User,
    parent_user: User,
    parent_headers: dict[str, str]
):
    response = client.post(
        "/students",
        headers=parent_headers,
        json={
            "student_code": "TPQ102",
            "full_name": "Unauthorized Student",
            "gender": "female",
            "date_of_birth": "2016-03-15",
            "address": "Test Address",
            "parent_id": parent_user.id,
            "teacher_id": teacher_user.id,
            "status": "active"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Administrator access is required"
    }


def test_student_creation_rejects_duplicate_code(
    client: TestClient,
    admin_user: User,
    assigned_student: Student,
    teacher_user: User,
    parent_user: User,
    admin_headers: dict[str, str]
):
    response = client.post(
        "/students",
        headers=admin_headers,
        json={
            "student_code": "tpq001",
            "full_name": "Duplicate Code Student",
            "gender": "male",
            "date_of_birth": "2015-05-10",
            "address": "Test Address",
            "parent_id": parent_user.id,
            "teacher_id": teacher_user.id,
            "status": "active"
        }
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": (
            "A student with this student code "
            "already exists"
        )
    }


def test_student_creation_rejects_future_birth_date(
    client: TestClient,
    admin_user: User,
    teacher_user: User,
    parent_user: User,
    admin_headers: dict[str, str]
):
    future_date = (
        date.today() + timedelta(days=1)
    ).isoformat()

    response = client.post(
        "/students",
        headers=admin_headers,
        json={
            "student_code": "TPQ103",
            "full_name": "Future Date Student",
            "gender": "male",
            "date_of_birth": future_date,
            "address": "Test Address",
            "parent_id": parent_user.id,
            "teacher_id": teacher_user.id,
            "status": "active"
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Date of birth cannot be in the future"
        )
    }


def test_teacher_sees_only_assigned_students(
    client: TestClient,
    assigned_student: Student,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.get(
        "/students",
        headers=teacher_headers
    )

    assert response.status_code == 200

    students = response.json()

    assert len(students) == 1

    assert students[0]["id"] == assigned_student.id
    assert students[0]["student_code"] == "TPQ001"


def test_parent_sees_only_own_children(
    client: TestClient,
    assigned_student: Student,
    other_student: Student,
    parent_headers: dict[str, str]
):
    response = client.get(
        "/students",
        headers=parent_headers
    )

    assert response.status_code == 200

    students = response.json()

    assert len(students) == 1

    assert students[0]["id"] == assigned_student.id
    assert students[0]["student_code"] == "TPQ001"


def test_teacher_can_view_assigned_student(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.get(
        f"/students/{assigned_student.id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == assigned_student.id
    assert response_data["teacher_id"] == (
        assigned_student.teacher_id
    )


def test_teacher_cannot_view_unassigned_student(
    client: TestClient,
    teacher_user: User,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.get(
        f"/students/{other_student.id}",
        headers=teacher_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "You do not have permission "
            "to view this student"
        )
    }


def test_parent_can_view_own_child(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.get(
        f"/students/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    assert response.json()["id"] == assigned_student.id


def test_parent_cannot_view_another_parents_child(
    client: TestClient,
    other_student: Student,
    parent_headers: dict[str, str]
):
    response = client.get(
        f"/students/{other_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "You do not have permission "
            "to view this student"
        )
    }


def test_admin_can_update_student(
    client: TestClient,
    assigned_student: Student,
    admin_user: User,
    admin_headers: dict[str, str]
):
    response = client.put(
        f"/students/{assigned_student.id}",
        headers=admin_headers,
        json={
            "full_name": "Updated Student Name",
            "address": "Updated Test Address"
        }
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["full_name"] == (
        "Updated Student Name"
    )
    assert response_data["address"] == (
        "Updated Test Address"
    )


def test_teacher_cannot_update_student(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.put(
        f"/students/{assigned_student.id}",
        headers=teacher_headers,
        json={
            "full_name": "Unauthorized Update"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Administrator access is required"
    }


def test_admin_can_deactivate_student(
    client: TestClient,
    assigned_student: Student,
    admin_user: User,
    admin_headers: dict[str, str]
):
    response = client.patch(
        f"/students/{assigned_student.id}/status",
        headers=admin_headers,
        json={
            "status": "inactive"
        }
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["message"] == (
        "Student deactivated successfully"
    )

    assert response_data["student"]["status"] == (
        "inactive"
    )


def test_admin_can_reactivate_student(
    client: TestClient,
    assigned_student: Student,
    admin_user: User,
    admin_headers: dict[str, str],
    db_session
):
    assigned_student.status = "inactive"

    db_session.commit()
    db_session.refresh(assigned_student)

    response = client.patch(
        f"/students/{assigned_student.id}/status",
        headers=admin_headers,
        json={
            "status": "active"
        }
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["message"] == (
        "Student activated successfully"
    )

    assert response_data["student"]["status"] == (
        "active"
    )


def test_teacher_cannot_change_student_status(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.patch(
        f"/students/{assigned_student.id}/status",
        headers=teacher_headers,
        json={
            "status": "inactive"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Administrator access is required"
    }


def test_parent_cannot_change_student_status(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.patch(
        f"/students/{assigned_student.id}/status",
        headers=parent_headers,
        json={
            "status": "inactive"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Administrator access is required"
    }


def test_duplicate_status_change_is_rejected(
    client: TestClient,
    assigned_student: Student,
    admin_user: User,
    admin_headers: dict[str, str]
):
    response = client.patch(
        f"/students/{assigned_student.id}/status",
        headers=admin_headers,
        json={
            "status": "active"
        }
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": "Student is already active"
    }


def test_student_endpoints_require_authentication(
    client: TestClient,
    assigned_student: Student
):
    list_response = client.get(
        "/students"
    )

    detail_response = client.get(
        f"/students/{assigned_student.id}"
    )

    assert list_response.status_code == 401
    assert detail_response.status_code == 401
