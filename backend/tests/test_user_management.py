from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.core.security import verify_password
from app.models.student import Student
from app.models.user import User

def test_admin_can_edit_teacher(client:TestClient,teacher_user:User,admin_headers:dict):
    r=client.put(f"/users/{teacher_user.id}",headers=admin_headers,json={"name":"Updated Teacher","email":"updated@example.com","role":"teacher"})
    assert r.status_code==200
    assert r.json()["name"]=="Updated Teacher"

def test_admin_can_deactivate_and_login_is_blocked(client:TestClient,teacher_user:User,admin_headers:dict):
    r=client.patch(f"/users/{teacher_user.id}/status",headers=admin_headers,json={"status":"inactive"})
    assert r.status_code==200
    login=client.post("/auth/login",json={"email":teacher_user.email,"password":"teacher123"})
    assert login.status_code==403

def test_admin_reset_requires_change(client:TestClient,teacher_user:User,admin_headers:dict,db_session:Session):
    r=client.patch(f"/users/{teacher_user.id}/reset-password",headers=admin_headers,json={"new_password":"Temporary123!","confirm_password":"Temporary123!"})
    assert r.status_code==200
    db_session.refresh(teacher_user)
    assert teacher_user.must_change_password is True
    assert verify_password("Temporary123!",teacher_user.password)

def test_user_can_change_password(client:TestClient,teacher_user:User,teacher_headers:dict,db_session:Session):
    r=client.post("/auth/change-password",headers=teacher_headers,json={"current_password":"teacher123","new_password":"NewTeacher123!","confirm_password":"NewTeacher123!"})
    assert r.status_code==200
    db_session.refresh(teacher_user)
    assert verify_password("NewTeacher123!",teacher_user.password)

def test_delete_linked_user_is_blocked(client:TestClient,teacher_user:User,assigned_student:Student,admin_headers:dict):
    r=client.delete(f"/users/{teacher_user.id}",headers=admin_headers)
    assert r.status_code==409

def test_delete_unused_parent(client:TestClient,db_session:Session,admin_headers:dict):
    user=User(name="Unused Parent",email="unused@example.com",password="hash",role="parent",status="active",must_change_password=False)
    db_session.add(user);db_session.commit();db_session.refresh(user)
    r=client.delete(f"/users/{user.id}",headers=admin_headers)
    assert r.status_code==204


def test_admin_can_create_user_with_profile_photo(client, admin_headers):
    photo = "data:image/jpeg;base64," + ("A" * 64)
    response = client.post("/users", headers=admin_headers, json={"name":"Photo Teacher","email":"photo.teacher@example.com","password":"StrongPass123","role":"teacher","photo_data":photo})
    assert response.status_code == 201
    assert response.json()["photo_data"] == photo

def test_rejects_unsupported_profile_photo(client, admin_headers):
    response = client.post("/users", headers=admin_headers, json={"name":"Bad Photo","email":"bad.photo@example.com","password":"StrongPass123","role":"teacher","photo_data":"data:image/svg+xml;base64,AAAA"})
    assert response.status_code == 400


def test_admin_can_update_profile_photo(client, admin_headers):
    created = client.post("/users", headers=admin_headers, json={"name":"Editable Photo","email":"editable.photo@example.com","password":"StrongPass123","role":"parent"}).json()
    photo = "data:image/webp;base64," + ("B" * 64)
    response = client.put(f"/users/{created['id']}", headers=admin_headers, json={"name":"Editable Photo","email":"editable.photo@example.com","role":"parent","photo_data":photo})
    assert response.status_code == 200
    assert response.json()["photo_data"] == photo
