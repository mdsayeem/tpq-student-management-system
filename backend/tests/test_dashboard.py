from datetime import date
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.attendance import Attendance
from app.models.iqra_progress import IqraProgress
from app.models.memorization import Memorization
from app.models.quran_progress import QuranProgress
from app.models.student import Student
from app.models.teacher_note import TeacherNote
from app.models.user import User


def create_attendance_record(
    db_session: Session,
    student: Student,
    recorded_by: User,
    attendance_date: date,
    attendance_status: str
) -> Attendance:
    """
    Create an attendance record directly
    in the isolated test database.
    """

    attendance = Attendance(
        student_id=student.id,
        attendance_date=attendance_date,
        status=attendance_status,
        remarks=f"Test {attendance_status} attendance",
        recorded_by=recorded_by.id
    )

    db_session.add(attendance)
    db_session.commit()
    db_session.refresh(attendance)

    return attendance


def create_iqra_record(
    db_session: Session,
    student: Student,
    recorded_by: User,
    progress_date: date,
    iqra_level: int,
    page_number: int,
    reading_quality: str
) -> IqraProgress:
    """
    Create an Iqra progress record directly
    in the isolated test database.
    """

    progress = IqraProgress(
        student_id=student.id,
        iqra_level=iqra_level,
        page_number=page_number,
        reading_quality=reading_quality,
        remarks="Test Iqra progress",
        progress_date=progress_date,
        recorded_by=recorded_by.id
    )

    db_session.add(progress)
    db_session.commit()
    db_session.refresh(progress)

    return progress


def create_quran_record(
    db_session: Session,
    student: Student,
    recorded_by: User,
    progress_date: date,
    surah_name: str,
    ayah_start: int,
    ayah_end: int,
    reading_quality: str,
    tajwid_score: int
) -> QuranProgress:
    """
    Create a Quran progress record directly
    in the isolated test database.
    """

    progress = QuranProgress(
        student_id=student.id,
        surah_name=surah_name,
        ayah_start=ayah_start,
        ayah_end=ayah_end,
        reading_quality=reading_quality,
        tajwid_score=tajwid_score,
        remarks="Test Quran progress",
        progress_date=progress_date,
        recorded_by=recorded_by.id
    )

    db_session.add(progress)
    db_session.commit()
    db_session.refresh(progress)

    return progress


def create_memorization_record(
    db_session: Session,
    student: Student,
    recorded_by: User,
    progress_date: date,
    surah_name: str,
    ayah_start: int,
    ayah_end: int,
    memorization_quality: str,
    revision_status: str,
    test_score: int
) -> Memorization:
    """
    Create a memorization record directly
    in the isolated test database.
    """

    progress = Memorization(
        student_id=student.id,
        surah_name=surah_name,
        ayah_start=ayah_start,
        ayah_end=ayah_end,
        memorization_quality=memorization_quality,
        revision_status=revision_status,
        test_score=test_score,
        remarks="Test memorization progress",
        progress_date=progress_date,
        recorded_by=recorded_by.id
    )

    db_session.add(progress)
    db_session.commit()
    db_session.refresh(progress)

    return progress


def create_teacher_note_record(
    db_session: Session,
    student: Student,
    recorded_by: User,
    visibility: str,
    note: str,
    category: str = "general",
    note_date: date | None = None
) -> TeacherNote:
    """
    Create a teacher note directly
    in the isolated test database.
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


def test_parent_dashboard_requires_parent_role(
    client: TestClient,
    admin_headers: dict[str, str]
):
    response = client.get(
        "/dashboard/parent",
        headers=admin_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Parent access is required"
    }


def test_parent_dashboard_requires_authentication(
    client: TestClient
):
    response = client.get(
        "/dashboard/parent"
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Not authenticated"
    }


def test_parent_dashboard_returns_only_own_children(
    client: TestClient,
    assigned_student: Student,
    other_student: Student,
    parent_user: User,
    parent_headers: dict[str, str]
):
    response = client.get(
        "/dashboard/parent",
        headers=parent_headers
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["parent_id"] == parent_user.id
    assert response_data["parent_name"] == "Test Parent"
    assert response_data["total_children"] == 1

    children = response_data["children"]

    assert len(children) == 1

    assert children[0]["student"]["id"] == (
        assigned_student.id
    )

    assert children[0]["student"]["id"] != (
        other_student.id
    )


def test_parent_dashboard_handles_missing_progress(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.get(
        "/dashboard/parent",
        headers=parent_headers
    )

    assert response.status_code == 200

    student_dashboard = (
        response.json()["children"][0]
    )

    assert student_dashboard["attendance_summary"] == {
        "total_records": 0,
        "present": 0,
        "absent": 0,
        "late": 0,
        "excused": 0,
        "attendance_percentage": 0.0
    }

    assert (
        student_dashboard["latest_iqra_progress"]
        is None
    )

    assert (
        student_dashboard["latest_quran_progress"]
        is None
    )

    assert (
        student_dashboard["latest_memorization"]
        is None
    )

    assert student_dashboard["teacher_notes"] == []


def test_attendance_summary_is_calculated_correctly(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    today = date.today()

    create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=today,
        attendance_status="present"
    )

    create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=today - timedelta(days=1),
        attendance_status="present"
    )

    create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=today - timedelta(days=2),
        attendance_status="absent"
    )

    create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=today - timedelta(days=3),
        attendance_status="late"
    )

    create_attendance_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        attendance_date=today - timedelta(days=4),
        attendance_status="excused"
    )

    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    attendance_summary = (
        response.json()["attendance_summary"]
    )

    assert attendance_summary["total_records"] == 5
    assert attendance_summary["present"] == 2
    assert attendance_summary["absent"] == 1
    assert attendance_summary["late"] == 1
    assert attendance_summary["excused"] == 1

    assert (
        attendance_summary["attendance_percentage"]
        == 40.0
    )


def test_dashboard_returns_latest_iqra_progress(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    today = date.today()

    create_iqra_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=today - timedelta(days=2),
        iqra_level=2,
        page_number=10,
        reading_quality="fair"
    )

    latest_progress = create_iqra_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=today,
        iqra_level=3,
        page_number=20,
        reading_quality="very_good"
    )

    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    progress = response.json()[
        "latest_iqra_progress"
    ]

    assert progress["id"] == latest_progress.id
    assert progress["iqra_level"] == 3
    assert progress["page_number"] == 20

    assert progress["reading_quality"] == (
        "very_good"
    )


def test_dashboard_returns_latest_quran_progress(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    today = date.today()

    create_quran_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=today - timedelta(days=2),
        surah_name="Al-Fatihah",
        ayah_start=1,
        ayah_end=7,
        reading_quality="good",
        tajwid_score=80
    )

    latest_progress = create_quran_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=today,
        surah_name="Al-Baqarah",
        ayah_start=1,
        ayah_end=10,
        reading_quality="very_good",
        tajwid_score=90
    )

    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    progress = response.json()[
        "latest_quran_progress"
    ]

    assert progress["id"] == latest_progress.id
    assert progress["surah_name"] == "Al-Baqarah"
    assert progress["ayah_start"] == 1
    assert progress["ayah_end"] == 10
    assert progress["tajwid_score"] == 90


def test_dashboard_returns_latest_memorization(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    today = date.today()

    create_memorization_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=today - timedelta(days=2),
        surah_name="Al-Ikhlas",
        ayah_start=1,
        ayah_end=4,
        memorization_quality="good",
        revision_status="revised",
        test_score=80
    )

    latest_progress = create_memorization_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=today,
        surah_name="An-Naba",
        ayah_start=1,
        ayah_end=15,
        memorization_quality="very_good",
        revision_status="in_progress",
        test_score=90
    )

    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    progress = response.json()[
        "latest_memorization"
    ]

    assert progress["id"] == latest_progress.id
    assert progress["surah_name"] == "An-Naba"
    assert progress["ayah_start"] == 1
    assert progress["ayah_end"] == 15

    assert progress["revision_status"] == (
        "in_progress"
    )

    assert progress["test_score"] == 90


def test_parent_dashboard_includes_parent_visible_notes(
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
        note="Student showed strong improvement."
    )

    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    notes = response.json()["teacher_notes"]

    assert len(notes) == 1
    assert notes[0]["id"] == visible_note.id

    assert notes[0]["visibility"] == (
        "parent_visible"
    )


def test_parent_dashboard_excludes_internal_notes(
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
        note="Parent-visible progress note."
    )

    internal_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="internal",
        category="concern",
        note="Private internal assessment note."
    )

    response = client.get(
        "/dashboard/parent",
        headers=parent_headers
    )

    assert response.status_code == 200

    notes = (
        response
        .json()["children"][0]["teacher_notes"]
    )

    returned_note_ids = {
        note["id"]
        for note in notes
    }

    assert visible_note.id in returned_note_ids
    assert internal_note.id not in returned_note_ids

    assert all(
        note["visibility"] == "parent_visible"
        for note in notes
    )


def test_parent_dashboard_returns_only_five_latest_notes(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    today = date.today()

    created_notes = []

    for days_ago in range(7):
        note = create_teacher_note_record(
            db_session=db_session,
            student=assigned_student,
            recorded_by=teacher_user,
            visibility="parent_visible",
            category="general",
            note=f"Visible note number {days_ago}",
            note_date=(
                today - timedelta(days=days_ago)
            )
        )

        created_notes.append(note)

    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    notes = response.json()["teacher_notes"]

    assert len(notes) == 5

    returned_note_ids = [
        note["id"]
        for note in notes
    ]

    expected_note_ids = [
        note.id
        for note in created_notes[:5]
    ]

    assert returned_note_ids == expected_note_ids


def test_teacher_dashboard_includes_internal_notes(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    visible_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="parent_visible",
        category="learning",
        note="Parent-visible note."
    )

    internal_note = create_teacher_note_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        visibility="internal",
        category="concern",
        note="Internal teacher note."
    )

    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    notes = response.json()["teacher_notes"]

    returned_note_ids = {
        note["id"]
        for note in notes
    }

    assert visible_note.id in returned_note_ids
    assert internal_note.id in returned_note_ids


def test_teacher_can_access_assigned_student_dashboard(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    assert response.json()["student"]["id"] == (
        assigned_student.id
    )


def test_teacher_cannot_access_unassigned_student_dashboard(
    client: TestClient,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.get(
        f"/dashboard/students/{other_student.id}",
        headers=teacher_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "You do not have permission to access "
            "this student dashboard"
        )
    }


def test_parent_can_access_own_child_dashboard(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.get(
        f"/dashboard/students/{assigned_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 200

    assert response.json()["student"]["id"] == (
        assigned_student.id
    )


def test_parent_cannot_access_another_child_dashboard(
    client: TestClient,
    other_student: Student,
    parent_headers: dict[str, str]
):
    response = client.get(
        f"/dashboard/students/{other_student.id}",
        headers=parent_headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "You do not have permission to access "
            "this student dashboard"
        )
    }


def test_admin_can_access_any_student_dashboard(
    client: TestClient,
    other_student: Student,
    admin_headers: dict[str, str]
):
    response = client.get(
        f"/dashboard/students/{other_student.id}",
        headers=admin_headers
    )

    assert response.status_code == 200

    assert response.json()["student"]["id"] == (
        other_student.id
    )


def test_student_dashboard_returns_404_for_missing_student(
    client: TestClient,
    admin_headers: dict[str, str]
):
    response = client.get(
        "/dashboard/students/999999",
        headers=admin_headers
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Student not found"
    }


def test_student_dashboard_requires_authentication(
    client: TestClient,
    assigned_student: Student
):
    response = client.get(
        f"/dashboard/students/{assigned_student.id}"
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Not authenticated"
    }


def test_parent_with_no_children_gets_empty_dashboard(
    client: TestClient,
    second_parent_user: User,
    second_parent_headers: dict[str, str]
):
    """
    This test creates only the second parent fixture.
    No student fixture is assigned to that parent.
    """

    response = client.get(
        "/dashboard/parent",
        headers=second_parent_headers
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["parent_id"] == (
        second_parent_user.id
    )

    assert response_data["parent_name"] == (
        "Second Test Parent"
    )

    assert response_data["total_children"] == 0
    assert response_data["children"] == []
