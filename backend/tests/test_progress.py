from datetime import date
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.iqra_progress import IqraProgress
from app.models.memorization import Memorization
from app.models.quran_progress import QuranProgress
from app.models.student import Student
from app.models.user import User


def create_iqra_record(
    db_session: Session,
    student: Student,
    recorded_by: User,
    progress_date: date | None = None,
    iqra_level: int = 3,
    page_number: int = 15,
    reading_quality: str = "good"
) -> IqraProgress:
    """
    Create an Iqra progress record directly
    inside the test database.
    """

    if progress_date is None:
        progress_date = date.today()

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
    progress_date: date | None = None,
    surah_name: str = "Al-Baqarah",
    ayah_start: int = 1,
    ayah_end: int = 10,
    reading_quality: str = "good",
    tajwid_score: int = 80
) -> QuranProgress:
    """
    Create a Quran progress record directly
    inside the test database.
    """

    if progress_date is None:
        progress_date = date.today()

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
    progress_date: date | None = None,
    surah_name: str = "An-Naba",
    ayah_start: int = 1,
    ayah_end: int = 10,
    memorization_quality: str = "good",
    revision_status: str = "in_progress",
    test_score: int = 80
) -> Memorization:
    """
    Create a memorization record directly
    inside the test database.
    """

    if progress_date is None:
        progress_date = date.today()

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


# ---------------------------------------------------------
# Iqra Progress Tests
# ---------------------------------------------------------


def test_teacher_can_create_iqra_progress_for_assigned_student(
    client: TestClient,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/iqra-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "iqra_level": 3,
            "page_number": 20,
            "reading_quality": "good",
            "remarks": "Reading is improving",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["student_id"] == (
        assigned_student.id
    )
    assert response_data["iqra_level"] == 3
    assert response_data["page_number"] == 20
    assert response_data["reading_quality"] == "good"
    assert response_data["recorded_by"] == teacher_user.id


def test_iqra_recorded_by_comes_from_jwt(
    client: TestClient,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/iqra-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "iqra_level": 2,
            "page_number": 10,
            "reading_quality": "fair",
            "remarks": "JWT recorder test",
            "progress_date": date.today().isoformat(),
            "recorded_by": second_teacher_user.id
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["recorded_by"] == teacher_user.id
    assert response_data["recorded_by"] != (
        second_teacher_user.id
    )


def test_teacher_cannot_create_iqra_for_unassigned_student(
    client: TestClient,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/iqra-progress",
        headers=teacher_headers,
        json={
            "student_id": other_student.id,
            "iqra_level": 3,
            "page_number": 15,
            "reading_quality": "good",
            "remarks": "Unauthorized Iqra progress",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Teachers can only manage Iqra progress "
            "for their assigned students"
        )
    }


def test_parent_cannot_create_iqra_progress(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.post(
        "/iqra-progress",
        headers=parent_headers,
        json={
            "student_id": assigned_student.id,
            "iqra_level": 3,
            "page_number": 15,
            "reading_quality": "good",
            "remarks": "Parent create attempt",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator or teacher access "
            "is required"
        )
    }


def test_duplicate_iqra_progress_is_rejected(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    create_iqra_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=date.today()
    )

    response = client.post(
        "/iqra-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "iqra_level": 4,
            "page_number": 25,
            "reading_quality": "very_good",
            "remarks": "Duplicate attempt",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": (
            "Iqra progress has already been recorded "
            "for this student on this date"
        )
    }


def test_future_iqra_progress_date_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    future_date = (
        date.today() + timedelta(days=1)
    ).isoformat()

    response = client.post(
        "/iqra-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "iqra_level": 3,
            "page_number": 15,
            "reading_quality": "good",
            "remarks": "Future date attempt",
            "progress_date": future_date
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": "Progress date cannot be in the future"
    }


def test_invalid_iqra_level_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/iqra-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "iqra_level": 7,
            "page_number": 15,
            "reading_quality": "good",
            "remarks": "Invalid level",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 422


def test_parent_sees_only_own_child_iqra_progress(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    other_student: Student,
    parent_headers: dict[str, str]
):
    own_progress = create_iqra_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=date.today()
    )

    create_iqra_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user,
        progress_date=date.today()
    )

    response = client.get(
        "/iqra-progress",
        headers=parent_headers
    )

    assert response.status_code == 200

    records = response.json()

    assert len(records) == 1
    assert records[0]["id"] == own_progress.id
    assert records[0]["student_id"] == (
        assigned_student.id
    )


def test_teacher_can_update_assigned_student_iqra_progress(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    progress = create_iqra_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user
    )

    response = client.put(
        f"/iqra-progress/{progress.id}",
        headers=teacher_headers,
        json={
            "page_number": 18,
            "reading_quality": "very_good",
            "remarks": "Improved reading"
        }
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["page_number"] == 18
    assert response_data["reading_quality"] == (
        "very_good"
    )
    assert response_data["recorded_by"] == teacher_user.id


def test_iqra_progress_rejected_for_inactive_student(
    client: TestClient,
    db_session: Session,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    assigned_student.status = "inactive"

    db_session.commit()
    db_session.refresh(assigned_student)

    response = client.post(
        "/iqra-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "iqra_level": 3,
            "page_number": 15,
            "reading_quality": "good",
            "remarks": "Inactive student attempt",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Iqra progress cannot be recorded "
            "for an inactive student"
        )
    }


# ---------------------------------------------------------
# Quran Progress Tests
# ---------------------------------------------------------


def test_teacher_can_create_quran_progress_for_assigned_student(
    client: TestClient,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/quran-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "Al-Baqarah",
            "ayah_start": 1,
            "ayah_end": 10,
            "reading_quality": "good",
            "tajwid_score": 85,
            "remarks": "Good Quran reading",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["student_id"] == (
        assigned_student.id
    )
    assert response_data["surah_name"] == "Al-Baqarah"
    assert response_data["ayah_start"] == 1
    assert response_data["ayah_end"] == 10
    assert response_data["tajwid_score"] == 85
    assert response_data["recorded_by"] == teacher_user.id


def test_teacher_cannot_create_quran_for_unassigned_student(
    client: TestClient,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/quran-progress",
        headers=teacher_headers,
        json={
            "student_id": other_student.id,
            "surah_name": "Al-Fatihah",
            "ayah_start": 1,
            "ayah_end": 7,
            "reading_quality": "good",
            "tajwid_score": 80,
            "remarks": "Unauthorized Quran progress",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Teachers can only manage Quran progress "
            "for their assigned students"
        )
    }


def test_parent_cannot_create_quran_progress(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.post(
        "/quran-progress",
        headers=parent_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "Al-Fatihah",
            "ayah_start": 1,
            "ayah_end": 7,
            "reading_quality": "good",
            "tajwid_score": 80,
            "remarks": "Parent create attempt",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 403


def test_invalid_quran_ayah_range_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/quran-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "Al-Baqarah",
            "ayah_start": 20,
            "ayah_end": 10,
            "reading_quality": "good",
            "tajwid_score": 80,
            "remarks": "Invalid ayah range",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Ayah end cannot be less than ayah start"
        )
    }


def test_invalid_quran_tajwid_score_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/quran-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "Al-Baqarah",
            "ayah_start": 1,
            "ayah_end": 10,
            "reading_quality": "good",
            "tajwid_score": 101,
            "remarks": "Invalid score",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 422


def test_duplicate_quran_progress_is_rejected(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    create_quran_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=date.today()
    )

    response = client.post(
        "/quran-progress",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "Al-Fatihah",
            "ayah_start": 1,
            "ayah_end": 7,
            "reading_quality": "excellent",
            "tajwid_score": 95,
            "remarks": "Duplicate date",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": (
            "Quran progress has already been recorded "
            "for this student on this date"
        )
    }


def test_parent_sees_only_own_child_quran_progress(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    other_student: Student,
    parent_headers: dict[str, str]
):
    own_progress = create_quran_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user
    )

    create_quran_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user
    )

    response = client.get(
        "/quran-progress",
        headers=parent_headers
    )

    assert response.status_code == 200

    records = response.json()

    assert len(records) == 1
    assert records[0]["id"] == own_progress.id
    assert records[0]["student_id"] == (
        assigned_student.id
    )


def test_teacher_can_delete_assigned_student_quran_progress(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    progress = create_quran_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user
    )

    progress_id = progress.id

    response = client.delete(
        f"/quran-progress/{progress_id}",
        headers=teacher_headers
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": "Quran progress deleted successfully",
        "deleted_progress_id": progress_id
    }

    deleted_progress = (
        db_session.query(QuranProgress)
        .filter(QuranProgress.id == progress_id)
        .first()
    )

    assert deleted_progress is None


# ---------------------------------------------------------
# Memorization Tests
# ---------------------------------------------------------


def test_teacher_can_create_memorization_for_assigned_student(
    client: TestClient,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/memorization",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "An-Naba",
            "ayah_start": 1,
            "ayah_end": 15,
            "memorization_quality": "good",
            "revision_status": "in_progress",
            "test_score": 82,
            "remarks": "Continue revision",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["student_id"] == (
        assigned_student.id
    )
    assert response_data["surah_name"] == "An-Naba"
    assert response_data["revision_status"] == (
        "in_progress"
    )
    assert response_data["test_score"] == 82
    assert response_data["recorded_by"] == teacher_user.id


def test_teacher_cannot_create_memorization_for_unassigned_student(
    client: TestClient,
    other_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/memorization",
        headers=teacher_headers,
        json={
            "student_id": other_student.id,
            "surah_name": "An-Naba",
            "ayah_start": 1,
            "ayah_end": 10,
            "memorization_quality": "good",
            "revision_status": "in_progress",
            "test_score": 80,
            "remarks": "Unauthorized memorization",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Teachers can only manage memorization "
            "for their assigned students"
        )
    }


def test_parent_cannot_create_memorization(
    client: TestClient,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    response = client.post(
        "/memorization",
        headers=parent_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "An-Naba",
            "ayah_start": 1,
            "ayah_end": 10,
            "memorization_quality": "good",
            "revision_status": "new",
            "test_score": 80,
            "remarks": "Parent create attempt",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 403


def test_memorization_invalid_ayah_range_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/memorization",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "An-Naba",
            "ayah_start": 20,
            "ayah_end": 10,
            "memorization_quality": "good",
            "revision_status": "new",
            "test_score": 80,
            "remarks": "Invalid range",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Ayah end cannot be less than ayah start"
        )
    }


def test_invalid_memorization_quality_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/memorization",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "An-Naba",
            "ayah_start": 1,
            "ayah_end": 10,
            "memorization_quality": "perfect",
            "revision_status": "new",
            "test_score": 80,
            "remarks": "Invalid quality",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Memorization quality must be "
            "needs_practice, fair, good, "
            "very_good, or excellent"
        )
    }


def test_invalid_revision_status_is_rejected(
    client: TestClient,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    response = client.post(
        "/memorization",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "An-Naba",
            "ayah_start": 1,
            "ayah_end": 10,
            "memorization_quality": "good",
            "revision_status": "finished",
            "test_score": 80,
            "remarks": "Invalid revision status",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Revision status must be new, "
            "in_progress, needs_revision, "
            "revised, or mastered"
        )
    }


def test_duplicate_memorization_record_is_rejected(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    create_memorization_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=date.today(),
        surah_name="An-Naba"
    )

    response = client.post(
        "/memorization",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "an-naba",
            "ayah_start": 11,
            "ayah_end": 20,
            "memorization_quality": "very_good",
            "revision_status": "revised",
            "test_score": 90,
            "remarks": "Duplicate surah and date",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": (
            "Memorization progress for this surah "
            "has already been recorded for this "
            "student on this date"
        )
    }


def test_different_surahs_same_date_are_allowed(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    create_memorization_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user,
        progress_date=date.today(),
        surah_name="An-Naba"
    )

    response = client.post(
        "/memorization",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "An-Naziat",
            "ayah_start": 1,
            "ayah_end": 10,
            "memorization_quality": "good",
            "revision_status": "new",
            "test_score": 75,
            "remarks": "Different surah",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 201

    assert response.json()["surah_name"] == "An-Naziat"


def test_parent_sees_only_own_child_memorization(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    second_teacher_user: User,
    assigned_student: Student,
    other_student: Student,
    parent_headers: dict[str, str]
):
    own_record = create_memorization_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user
    )

    create_memorization_record(
        db_session=db_session,
        student=other_student,
        recorded_by=second_teacher_user
    )

    response = client.get(
        "/memorization",
        headers=parent_headers
    )

    assert response.status_code == 200

    records = response.json()

    assert len(records) == 1
    assert records[0]["id"] == own_record.id
    assert records[0]["student_id"] == (
        assigned_student.id
    )


def test_parent_cannot_update_memorization(
    client: TestClient,
    db_session: Session,
    teacher_user: User,
    assigned_student: Student,
    parent_headers: dict[str, str]
):
    record = create_memorization_record(
        db_session=db_session,
        student=assigned_student,
        recorded_by=teacher_user
    )

    response = client.put(
        f"/memorization/{record.id}",
        headers=parent_headers,
        json={
            "revision_status": "mastered",
            "test_score": 100
        }
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": (
            "Administrator or teacher access "
            "is required"
        )
    }


def test_memorization_rejected_for_inactive_student(
    client: TestClient,
    db_session: Session,
    assigned_student: Student,
    teacher_headers: dict[str, str]
):
    assigned_student.status = "inactive"

    db_session.commit()
    db_session.refresh(assigned_student)

    response = client.post(
        "/memorization",
        headers=teacher_headers,
        json={
            "student_id": assigned_student.id,
            "surah_name": "An-Naba",
            "ayah_start": 1,
            "ayah_end": 10,
            "memorization_quality": "good",
            "revision_status": "new",
            "test_score": 80,
            "remarks": "Inactive student attempt",
            "progress_date": date.today().isoformat()
        }
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": (
            "Memorization progress cannot be recorded "
            "for an inactive student"
        )
    }


# ---------------------------------------------------------
# General Authentication Tests
# ---------------------------------------------------------


def test_progress_endpoints_require_authentication(
    client: TestClient,
    assigned_student: Student
):
    iqra_response = client.get(
        "/iqra-progress"
    )

    quran_response = client.get(
        "/quran-progress"
    )

    memorization_response = client.get(
        "/memorization"
    )

    iqra_student_response = client.get(
        f"/iqra-progress/student/{assigned_student.id}"
    )

    assert iqra_response.status_code == 401
    assert quran_response.status_code == 401
    assert memorization_response.status_code == 401
    assert iqra_student_response.status_code == 401
