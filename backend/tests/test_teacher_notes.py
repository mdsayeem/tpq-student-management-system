from datetime import date
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.student import Student
from app.models.teacher_note import TeacherNote
from app.models.user import User


def create_teacher_note_record(
    db_session: Session,
    student: Student,
    recorded_by: User,
    visibility: str = "parent_visible",
    category: str = "general",
    note: str = "Test teacher note",
    note_date: date | None = None
) -> TeacherNote:
    """
    Create a teacher note directly in the isolated
    test database.

    This helper is used for GET, PUT, DELETE,
    and privacy tests.
    """

    if note_date is None:
        note_date = date.today()

    teacher_note = TeacherNote(
        student_id=student.id,
        category=category,
        note=note,
        visibility=visibility,
        note_date=note_date,
        recorded_by=recorded_by.id
    )

    db_session.add(teacher_note)
    db_session.commit()
    db_session.refresh(teacher_note)

    return teacher_note


def test_teacher_can_create_parent_visible_note(
    client: TestClient,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/teacher-notes",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "category": "achievement",
            "note": (
                "The student showed strong improvement "
                "in reading fluency."
            ),
            "visibility": "parent_visible",
            "note_date": date.today().isoformat()
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["student_id"] == (
        assigned_student.id
    )

    assert response_data["category"] == "achievement"

    assert response_data["visibility"] == (
        "parent_visible"
    )

    assert response_data["recorded_by"] == (
        teacher_user.id
    )


def test_teacher_can_create_internal_note(
    client: TestClient,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/teacher-notes",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "category": "concern",
            "note": (
                "Additional individual assessment "
                "is required."
            ),
            "visibility": "internal",
            "note_date": date.today().isoformat()
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["visibility"] == "internal"

    assert response_data["recorded_by"] == (
        teacher_user.id
    )


def test_recorded_by_is_taken_from_jwt(
    client: TestClient,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    """
    Even if recorded_by is included as an extra
    request field, the backend must use the
    authenticated teacher's ID.
    """

    response = client.post(
        "/teacher-notes",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "category": "learning",
            "note": (
                "The student should continue practising."
            ),
            "visibility": "parent_visible",
            "note_date": date.today().isoformat(),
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


def test_teacher_cannot_create_note_for_unassigned_student(
    client: TestClient,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/teacher-notes",
        headers=teacher_headers,
        json={
            "student_id": other_student.id,
            "category": "general",
            "note": "Unauthorized teacher note attempt.",
            "visibility": "parent_visible",
            "note_date": date.today().isoformat()
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Teachers can only manage notes "
            "for their assigned students"
        )
    }


def test_parent_cannot_create_teacher_note(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.post(
        "/teacher-notes",
        headers=parent_headers,
        json={
            "student_id": assigned_student.id,
            "category": "general",
            "note": "Parent attempted to create a note.",
            "visibility": "parent_visible",
            "note_date": date.today().isoformat()
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator or teacher access "
            "is required"
        )
    }


def test_admin_can_create_note_for_any_student(
    client: TestClient,
    admin_user: User,
    other_student: Student,
    admin_headers: dict[str, str]
):
    response = client.post(
        "/teacher-notes",
        headers=admin_headers,
        json={
            "student_id": other_student.id,
            "category": "general",
            "note": "Administrator-generated student note.",
            "visibility": "internal",
            "note_date": date.today().isoformat()
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["student_id"] == (
        other_student.id
    )

    assert response_data["visibility"] == "internal"

    assert response_data["recorded_by"] == (
        admin_user.id
    )


def test_invalid_note_category_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/teacher-notes",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "category": "random",
            "note": "Invalid category test note.",
            "visibility": "parent_visible",
            "note_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Category must be general, behavior, "
            "learning, achievement, or concern"
        )
    }


def test_invalid_note_visibility_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/teacher-notes",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "category": "general",
            "note": "Invalid visibility test note.",
            "visibility": "public",
            "note_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Visibility must be parent_visible "
            "or internal"
        )
    }


def test_future_note_date_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    future_date = (
        date.today() + timedelta(days=1)
    ).isoformat()

    response = client.post(
        "/teacher-notes",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "category": "general",
            "note": "Future note date test.",
            "visibility": "parent_visible",
            "note_date": future_date
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": "Note date cannot be in the future"
    }


def test_note_cannot_be_created_for_inactive_student(
    client: TestClient,
    db_session: Session,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    assigned_student.status = "inactive"

    db_session.commit()
    db_session.refresh(assigned_student)

    response = client.post(
        "/teacher-notes",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "category": "general",
            "note": "Inactive student note test.",
            "visibility": "parent_visible",
            "note_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "A new note cannot be recorded "
            "for an inactive student"
        )
    }


def test_teacher_sees_notes_for_assigned_students_only(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    assigned_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="internal",
        category="learning",
        note="Assigned student internal note."
    )

    create_teacher_note_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        visibility="parent_visible",
        category="general",
        note="Other student note."
    )

    response = client.get(
        "/teacher-notes",
        headers=teacher_headers
    )

    assert response.status_code == 200

    notes = response.json()

    assert len(notes) == 1
    assert notes[0]["id"] == assigned_note.id
    assert notes[0]["student_id"] == (
        assigned_student.id
    )


def test_teacher_can_see_internal_notes_for_assigned_student(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    internal_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="internal",
        category="concern",
        note="Internal assessment is required."
    )

    response = client.get(
        f"/teacher-notes/{internal_note.id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == internal_note.id
    assert response_data["visibility"] == "internal"


def test_parent_list_returns_only_parent_visible_notes(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    visible_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="parent_visible",
        category="achievement",
        note="Visible achievement note."
    )

    create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="internal",
        category="concern",
        note="Private internal concern."
    )

    response = client.get(
        "/teacher-notes",
        headers=parent_headers
    )

    assert response.status_code == 200

    notes = response.json()

    assert len(notes) == 1
    assert notes[0]["id"] == visible_note.id
    assert notes[0]["visibility"] == (
        "parent_visible"
    )


def test_parent_student_history_excludes_internal_notes(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    visible_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="parent_visible",
        category="learning",
        note="Parent-visible learning observation."
    )

    create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="internal",
        category="concern",
        note="Internal observation."
    )

    response = client.get(
        f"/teacher-notes/student/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    notes = response.json()

    assert len(notes) == 1
    assert notes[0]["id"] == visible_note.id
    assert notes[0]["visibility"] == (
        "parent_visible"
    )


def test_parent_cannot_filter_for_internal_notes(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.get(
        "/teacher-notes",
        headers=parent_headers,
        params={
            "student_id": assigned_student.id,
            "visibility": "internal"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Parents cannot access internal "
            "teacher notes"
        )
    }


def test_parent_cannot_filter_student_history_for_internal_notes(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.get(
        f"/teacher-notes/student/{assigned_student.id}",
        headers=parent_headers,
        params={
            "visibility": "internal"
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Parents cannot access internal "
            "teacher notes"
        )
    }


def test_parent_cannot_access_internal_note_by_id(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    internal_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="internal",
        category="concern",
        note="Private internal note."
    )

    response = client.get(
        f"/teacher-notes/{internal_note.id}",
        headers=parent_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "This teacher note is not available "
            "to parents"
        )
    }


def test_parent_can_access_parent_visible_note_by_id(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    visible_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="parent_visible",
        category="achievement",
        note="Visible achievement note."
    )

    response = client.get(
        f"/teacher-notes/{visible_note.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == visible_note.id

    assert response_data["visibility"] == (
        "parent_visible"
    )


def test_parent_cannot_access_another_parents_child_notes(
    client: TestClient,
    db_session: Session,
    second_teacher_user: User,
    other_student: Student,
    parent_headers: dict[str, str]
):
    create_teacher_note_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        visibility="parent_visible",
        category="general",
        note="Another parent's child note."
    )

    response = client.get(
        f"/teacher-notes/student/{other_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "You do not have permission to access "
            "teacher notes for this student"
        )
    }


def test_teacher_can_update_note_for_assigned_student(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    teacher_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="parent_visible",
        category="general",
        note="Original test note."
    )

    response = client.put(
        f"/teacher-notes/{teacher_note.id}",
        headers=teacher_headers,
        json={
            "category": "achievement",
            "note": "Updated achievement note.",
            "visibility": "parent_visible"
        }
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["category"] == "achievement"

    assert response_data["note"] == (
        "Updated achievement note."
    )

    assert response_data["recorded_by"] == (
        teacher_user.id
    )


def test_teacher_cannot_update_note_for_unassigned_student(
    client: TestClient,
    db_session: Session,
    second_teacher_user: User,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    teacher_note = create_teacher_note_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        visibility="parent_visible",
        category="general",
        note="Other student's note."
    )

    response = client.put(
        f"/teacher-notes/{teacher_note.id}",
        headers=teacher_headers,
        json={
            "note": "Unauthorized updated note."
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Teachers can only manage notes "
            "for their assigned students"
        )
    }


def test_parent_cannot_update_teacher_note(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    teacher_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user
    )

    response = client.put(
        f"/teacher-notes/{teacher_note.id}",
        headers=parent_headers,
        json={
            "note": "Parent update attempt."
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator or teacher access "
            "is required"
        )
    }


def test_teacher_can_delete_note_for_assigned_student(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    teacher_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user
    )

    note_id = teacher_note.id

    response = client.delete(
        f"/teacher-notes/{note_id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": "Teacher note deleted successfully",
        "deleted_note_id": note_id
    }

    deleted_note = (
        db_session.query(TeacherNote)
        .filter(TeacherNote.id == note_id)
        .first()
    )

    assert deleted_note is None


def test_parent_cannot_delete_teacher_note(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    teacher_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user
    )

    response = client.delete(
        f"/teacher-notes/{teacher_note.id}",
        headers=parent_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator or teacher access "
            "is required"
        )
    }


def test_note_search_respects_parent_visibility(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    visible_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="parent_visible",
        category="learning",
        note="Student improved reading fluency."
    )

    create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="internal",
        category="concern",
        note="Private fluency assessment."
    )

    response = client.get(
        "/teacher-notes",
        headers=parent_headers,
        params={
            "search": "fluency"
        }
    )

    assert response.status_code == 200

    notes = response.json()

    assert len(notes) == 1
    assert notes[0]["id"] == visible_note.id
    assert notes[0]["visibility"] == (
        "parent_visible"
    )


def test_teacher_note_endpoints_require_authentication(
    client: TestClient,
    assigned_student: Student
):
    list_response = client.get(
        "/teacher-notes"
    )

    student_response = client.get(
        f"/teacher-notes/student/{assigned_student.id}"
    )

    create_response = client.post(
        "/teacher-notes",
        json={
            "student_id": assigned_student.id,
            "category": "general",
            "note": "No authentication test note.",
            "visibility": "parent_visible",
            "note_date": date.today().isoformat()
        }
    )

    assert list_response.status_code == 401
    assert student_response.status_code == 401
    assert create_response.status_code == 401
