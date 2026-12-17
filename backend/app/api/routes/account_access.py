"""Public registration requests and single-use password recovery."""
from datetime import datetime, timedelta, timezone
import hashlib
import os
import secrets
import smtplib
from email.message import EmailMessage
from threading import Lock
from time import monotonic
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field, model_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.dependencies.roles import require_admin
from app.core.security import hash_password
from app.database.dependencies import get_db
from app.models.account_request import RegistrationRequest, PasswordResetToken
from app.models.user import User

router = APIRouter(tags=["Account access"])
_lock = Lock()
_attempts = {}
def limit(request: Request, action: str, window: int = 900, max_attempts: int = 5):
    # Single-instance throttle; production deployments should use a shared store/proxy limit.
    now = monotonic()
    key = (action, request.client.host if request.client else "unknown")
    with _lock:
        if len(_attempts) > 10000:
            _attempts.clear()
        history = [t for t in _attempts.get(key, []) if now - t < window]
        if len(history) >= max_attempts:
            raise HTTPException(429, "Too many requests. Try again later.")
        history.append(now)
        _attempts[key] = history

class RegistrationInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    role: str = Field(pattern="^(teacher|parent)$")
    password: str = Field(min_length=8, max_length=72)
    confirm_password: str
    @model_validator(mode="after")
    def validate(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self

class ForgotInput(BaseModel):
    email: EmailStr

class ResetInput(BaseModel):
    token: str = Field(min_length=30, max_length=200)
    new_password: str = Field(min_length=8, max_length=72)
    confirm_password: str
    @model_validator(mode="after")
    def validate(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self

def send_reset(email: str, link: str):
    host = os.getenv("SMTP_HOST")
    sender = os.getenv("SMTP_FROM")
    if not host or not sender:
        raise RuntimeError("SMTP email delivery is not configured")
    message = EmailMessage()
    message["Subject"] = "TPQ Darussalam - Atur ulang kata sandi"
    message["From"] = sender
    message["To"] = email
    message.set_content("Gunakan tautan ini untuk mengatur ulang kata sandi (berlaku 20 menit):\n" + link)
    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=15) as smtp:
        smtp.starttls()
        username = os.getenv("SMTP_USERNAME")
        if username:
            smtp.login(username, os.environ["SMTP_PASSWORD"])
        smtp.send_message(message)

@router.post("/auth/register", status_code=202)
def register(data: RegistrationInput, request: Request, db: Session = Depends(get_db)):
    limit(request, "register")
    email = str(data.email).strip().lower()
    if db.query(User).filter(User.email == email).first() or db.query(RegistrationRequest).filter(RegistrationRequest.email == email).first():
        raise HTTPException(409, "An account or request with this email already exists")
    item = RegistrationRequest(name=data.name.strip(), email=email, password_hash=hash_password(data.password), requested_role=data.role, status="pending")
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Registration request already exists")
    return {"message": "Registration submitted. Wait for administrator approval."}

@router.get("/admin/registration-requests")
def list_requests(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [{"id":r.id,"name":r.name,"email":r.email,"role":r.requested_role,"status":r.status,"created_at":r.created_at} for r in db.query(RegistrationRequest).order_by(RegistrationRequest.id.desc()).all()]

@router.post("/admin/registration-requests/{request_id}/approve")
def approve(request_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    item = db.query(RegistrationRequest).filter(RegistrationRequest.id == request_id).first()
    if not item or item.status != "pending":
        raise HTTPException(404, "Pending request not found")
    if db.query(User).filter(User.email == item.email).first():
        raise HTTPException(409, "User already exists")
    user = User(name=item.name,email=item.email,password=item.password_hash,role=item.requested_role,status="active",must_change_password=False)
    db.add(user)
    item.status = "approved"
    item.reviewed_by = admin.id
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Unable to approve duplicate account")
    return {"message":"Registration approved","user_id":user.id}

@router.post("/admin/registration-requests/{request_id}/reject")
def reject(request_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    item = db.query(RegistrationRequest).filter(RegistrationRequest.id == request_id).first()
    if not item or item.status != "pending":
        raise HTTPException(404, "Pending request not found")
    item.status = "rejected"
    item.reviewed_by = admin.id
    item.password_hash = ""  # discard credential after rejection
    db.commit()
    return {"message":"Registration rejected"}

@router.post("/auth/forgot-password")
def forgot(data: ForgotInput, request: Request, db: Session = Depends(get_db)):
    limit(request, "forgot")
    if not os.getenv("SMTP_HOST") or not os.getenv("SMTP_FROM") or not os.getenv("FRONTEND_URL"):
        raise HTTPException(503, "Email recovery is not configured. Contact the administrator.")
    user = db.query(User).filter(User.email == str(data.email).lower(), User.status == "active").first()
    if user:
        token = secrets.token_urlsafe(32)
        record = PasswordResetToken(user_id=user.id,token_hash=hashlib.sha256(token.encode()).hexdigest(),expires_at=datetime.now(timezone.utc)+timedelta(minutes=20))
        db.add(record)
        db.flush()
        url = os.environ["FRONTEND_URL"].rstrip("/") + "/reset-password?token=" + quote(token)
        try:
            send_reset(user.email,url)
            db.commit()
        except Exception:
            db.rollback()
            # Do not leak delivery details or account existence.
            raise HTTPException(503, "Email service temporarily unavailable")
    return {"message":"If the account exists, a reset link has been sent."}

@router.post("/auth/reset-password")
def reset(data: ResetInput, request: Request, db: Session = Depends(get_db)):
    limit(request, "reset", max_attempts=10)
    digest = hashlib.sha256(data.token.encode()).hexdigest()
    record = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == digest).first()
    now = datetime.now(timezone.utc)
    if not record or record.used_at:
        raise HTTPException(400, "Invalid or expired reset link")
    expires = record.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= now:
        raise HTTPException(400, "Invalid or expired reset link")
    user = db.query(User).filter(User.id == record.user_id, User.status == "active").first()
    if not user:
        raise HTTPException(400, "Invalid or expired reset link")
    user.password = hash_password(data.new_password)
    user.must_change_password = False
    record.used_at = now
    # Invalidate all outstanding reset links for this account.
    for other in db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None)).all():
        other.used_at = now
    db.commit()
    return {"message":"Password changed. Please sign in again."}
