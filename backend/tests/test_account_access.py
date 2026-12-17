from app.models.account_request import RegistrationRequest, PasswordResetToken
from app.models.user import User
from app.core.security import verify_password
from datetime import datetime, timedelta, timezone
import hashlib

def test_register_approve_and_login(client, admin_headers, db_session):
    data={"name":"New Parent","email":"newparent@example.com","role":"parent","password":"StrongPassword123!","confirm_password":"StrongPassword123!"}
    r=client.post('/auth/register',json=data)
    assert r.status_code==202, r.text
    assert client.post('/auth/login',json={'email':data['email'],'password':data['password']}).status_code==401
    r=client.get('/admin/registration-requests',headers=admin_headers)
    assert r.status_code==200
    rid=r.json()[0]['id']
    assert client.post(f'/admin/registration-requests/{rid}/approve').status_code==401
    r=client.post(f'/admin/registration-requests/{rid}/approve',headers=admin_headers)
    assert r.status_code==200,r.text
    assert client.post('/auth/login',json={'email':data['email'],'password':data['password']}).status_code==200
    assert db_session.query(User).filter_by(email=data['email']).first().role=='parent'

def test_reject_request(client,admin_headers,db_session):
    data={"name":"New Teacher","email":"newteacher@example.com","role":"teacher","password":"StrongPassword123!","confirm_password":"StrongPassword123!"}
    assert client.post('/auth/register',json=data).status_code==202
    rid=db_session.query(RegistrationRequest).filter_by(email=data['email']).first().id
    assert client.post(f'/admin/registration-requests/{rid}/reject',headers=admin_headers).status_code==200
    assert db_session.query(User).filter_by(email=data['email']).first() is None

def test_password_reset_token_once(client,db_session,admin_user):
    raw='x'*45
    db_session.add(PasswordResetToken(user_id=admin_user.id,token_hash=hashlib.sha256(raw.encode()).hexdigest(),expires_at=datetime.now(timezone.utc)+timedelta(minutes=20)))
    db_session.commit()
    r=client.post('/auth/reset-password',json={'token':raw,'new_password':'BrandNewPassword123!','confirm_password':'BrandNewPassword123!'})
    assert r.status_code==200,r.text
    assert verify_password('BrandNewPassword123!',admin_user.password)
    assert client.post('/auth/reset-password',json={'token':raw,'new_password':'OtherPassword123!','confirm_password':'OtherPassword123!'}).status_code==400
