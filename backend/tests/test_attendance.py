from datetime import date
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.attendance import Attendance
from app.models.student import Student
from app.models.user import User


def create_attendance_record(
    db_session: Session,
    student: Student,
    recorded_by: User,
    attendance_date: date | None = None,
    attendance_status: str = "present",
    remarks: str | None = "Test attendance record"
) -> Attendance:
    """
    Create an attendance record directly in the
    isolated test database.

    This helper is useful when testing GET, PUT,
    and DELETE endpoints.
    """

    if attendance_date is None:
        attendance_date = date.today()

    attendance = Attendance(
        student_id=student.id,
        attendance_date=attendance_date,
        status=attendance_status,
        remarks=remarks,
        recorded_by=recorded_by.id
    )

    db_session.add(attendance)
    db_session.commit()
    db_session.refresh(attendance)

    return attendance


def test_teacher_can_create_attendance_for_assigned_student(
    client: TestClient,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/attendance",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "present",
            "remarks": "Student attended on time"
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["student_id"] == (
        assigned_student.id
    )

    assert response_data["status"] == "present"

    assert response_data["remarks"] == (
        "Student attended on time"
    )

    assert response_data["recorded_by"] == (
        teacher_user.id
    )


def test_recorded_by_is_taken_from_jwt(
    client: TestClient,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/attendance",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "late",
            "remarks": "Student arrived ten minutes late"
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["recorded_by"] == (
        teacher_user.id
    )


def test_request_does_not_accept_recorded_by_as_required_field(
    client: TestClient,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    """
    Even if an extra recorded_by value is supplied,
    Pydantic ignores the extra field under the current
    schema configuration.

    The backend must still use the logged-in teacher ID.
    """

    response = client.post(
        "/attendance",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "present",
            "remarks": "JWT recorder verification",
            "recorded_by": second_teacher_user.id
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["recorded_by"] == (
        teacher_user.id
    )

    assert response_data["recorded_by"] != (
        second_teacher_user.id
    )


def test_teacher_cannot_create_attendance_for_unassigned_student(
    client: TestClient,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/attendance",
        headers=teacher_headers,
        json={
            "student_id": other_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "present",
            "remarks": "Unauthorized attendance"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Teachers can only manage attendance "
            "for their assigned students"
        )
    }


def test_parent_cannot_create_attendance(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.post(
        "/attendance",
        headers=parent_headers,
        json={
            "student_id": assigned_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "present",
            "remarks": "Parent attempted attendance"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator or teacher access "
            "is required"
        )
    }


def test_admin_can_create_attendance_for_any_student(
    client: TestClient,
    admin_user: User,
    other_student: Student,
    admin_headers: dict[str, str]
):
    response = client.post(
        "/attendance",
        headers=admin_headers,
        json={
            "student_id": other_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "excused",
            "remarks": "Approved absence"
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["student_id"] == (
        other_student.id
    )

    assert response_data["status"] == "excused"

    assert response_data["recorded_by"] == (
        admin_user.id
    )


def test_duplicate_attendance_is_rejected(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today()
    )

    response = client.post(
        "/attendance",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "absent",
            "remarks": "Duplicate attendance attempt"
        }
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": (
            "Attendance has already been recorded "
            "for this student on this date"
        )
    }


def test_future_attendance_date_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    future_date = (
        date.today() + timedelta(days=1)
    ).isoformat()

    response = client.post(
        "/attendance",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "attendance_date": future_date,
            "status": "present",
            "remarks": "Future attendance attempt"
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Attendance cannot be recorded "
            "for a future date"
        )
    }


def test_invalid_attendance_status_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/attendance",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "holiday",
            "remarks": "Invalid status test"
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Attendance status must be present, "
            "absent, late, or excused"
        )
    }


def test_attendance_cannot_be_created_for_inactive_student(
    client: TestClient,
    db_session: Session,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    assigned_student.status = "inactive"

    db_session.commit()
    db_session.refresh(assigned_student)

    response = client.post(
        "/attendance",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "present",
            "remarks": "Inactive student test"
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Attendance cannot be recorded "
            "for an inactive student"
        )
    }


def test_teacher_sees_only_assigned_students_attendance(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    assigned_attendance = create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today()
    )

    create_attendance_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        attendance_date=date.today()
    )

    response = client.get(
        "/attendance",
        headers=teacher_headers
    )

    assert response.status_code == 200

    records = response.json()

    assert len(records) == 1

    assert records[0]["id"] == assigned_attendance.id
    assert records[0]["student_id"] == (
        assigned_student.id
    )


def test_parent_sees_only_own_child_attendance(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    other_student: Student,
    parent_headers: dict[str, str]
):
    own_child_attendance = create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today()
    )

    create_attendance_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        attendance_date=date.today()
    )

    response = client.get(
        "/attendance",
        headers=parent_headers
    )

    assert response.status_code == 200

    records = response.json()

    assert len(records) == 1

    assert records[0]["id"] == own_child_attendance.id

    assert records[0]["student_id"] == (
        assigned_student.id
    )


def test_parent_can_view_own_child_attendance_history(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today()
    )

    response = client.get(
        f"/attendance/student/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    records = response.json()

    assert len(records) == 1
    assert records[0]["student_id"] == (
        assigned_student.id
    )


def test_parent_cannot_view_another_child_attendance(
    client: TestClient,
    db_session: Session,
    second_teacher_user: User,
    other_student: Student,
    parent_user: User,
    parent_headers: dict[str, str]
):
    create_attendance_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        attendance_date=date.today()
    )

    response = client.get(
        f"/attendance/student/{other_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "You do not have permission to access "
            "attendance for this student"
        )
    }


def test_teacher_can_view_attendance_by_id_for_assigned_student(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    attendance = create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today()
    )

    response = client.get(
        f"/attendance/{attendance.id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == attendance.id
    assert response_data["student_id"] == (
        assigned_student.id
    )


def test_teacher_cannot_view_unassigned_attendance_by_id(
    client: TestClient,
    db_session: Session,
    second_teacher_user: User,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    attendance = create_attendance_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        attendance_date=date.today()
    )

    response = client.get(
        f"/attendance/{attendance.id}",
        headers=teacher_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "You do not have permission to access "
            "attendance for this student"
        )
    }


def test_teacher_can_update_assigned_student_attendance(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    attendance = create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today(),
        attendance_status="present"
    )

    response = client.put(
        f"/attendance/{attendance.id}",
        headers=teacher_headers,
        json={
            "status": "late",
            "remarks": "Corrected to late arrival"
        }
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["status"] == "late"

    assert response_data["remarks"] == (
        "Corrected to late arrival"
    )

    assert response_data["recorded_by"] == (
        teacher_user.id
    )


def test_teacher_cannot_update_unassigned_student_attendance(
    client: TestClient,
    db_session: Session,
    second_teacher_user: User,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    attendance = create_attendance_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        attendance_date=date.today()
    )

    response = client.put(
        f"/attendance/{attendance.id}",
        headers=teacher_headers,
        json={
            "status": "absent"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Teachers can only manage attendance "
            "for their assigned students"
        )
    }


def test_parent_cannot_update_attendance(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    attendance = create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today()
    )

    response = client.put(
        f"/attendance/{attendance.id}",
        headers=parent_headers,
        json={
            "status": "absent"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator or teacher access "
            "is required"
        )
    }


def test_teacher_can_delete_assigned_student_attendance(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    attendance = create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today()
    )

    response = client.delete(
        f"/attendance/{attendance.id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": (
            "Attendance record deleted successfully"
        ),
        "deleted_attendance_id": attendance.id
    }

    deleted_record = (
        db_session.query(Attendance)
        .filter(Attendance.id == attendance.id)
        .first()
    )

    assert deleted_record is None


def test_parent_cannot_delete_attendance(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    attendance = create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=date.today()
    )

    response = client.delete(
        f"/attendance/{attendance.id}",
        headers=parent_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator or teacher access "
            "is required"
        )
    }


def test_attendance_endpoints_require_authentication(
    client: TestClient,
    assigned_student: Student
):
    list_response = client.get(
        "/attendance"
    )

    student_response = client.get(
        f"/attendance/student/{assigned_student.id}"
    )

    create_response = client.post(
        "/attendance",
        json={
            "student_id": assigned_student.id,
            "attendance_date": date.today().isoformat(),
            "status": "present",
            "remarks": "No token"
        }
    )

    assert list_response.status_code == 401
    assert student_response.status_code == 401
    assert create_response.status_code == 401
