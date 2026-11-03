from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_admin
from app.core.security import hash_password
from app.database.dependencies import get_db
from app.models.attendance import Attendance
from app.models.iqra_progress import IqraProgress
from app.models.memorization import Memorization
from app.models.quran_progress import QuranProgress
from app.models.student import Student
from app.models.teacher_note import TeacherNote
from app.models.user import User
from app.schemas.user import AdminPasswordReset, UserActionResponse, UserCreate, UserResponse, UserStatusUpdate, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])

def validate_photo(photo_data: str | None) -> str | None:
    if photo_data in {None, ""}:
        return None
    allowed = ("data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")
    if not photo_data.startswith(allowed):
        raise HTTPException(status_code=400, detail="Photo must be a JPEG, PNG, or WebP image")
    if len(photo_data) > 750000:
        raise HTTPException(status_code=400, detail="Photo is too large")
    return photo_data

def get_managed_user(user_id: int, db: Session) -> User:
    user=db.query(User).filter(User.id==user_id).first()
    if user is None: raise HTTPException(status_code=404, detail="User not found")
    if user.role not in {"teacher","parent"}:
        raise HTTPException(status_code=400, detail="Only teacher and parent accounts can be managed here")
    return user

def normalize_role(role: str) -> str:
    role=role.strip().lower()
    if role not in {"admin","teacher","parent"}: raise HTTPException(status_code=400,detail="Role must be admin, teacher, or parent")
    return role

@router.post("",response_model=UserResponse,status_code=status.HTTP_201_CREATED)
def create_user(user_data: UserCreate,current_user: User=Depends(require_admin),db: Session=Depends(get_db)):
    email=str(user_data.email).strip().lower()
    if db.query(User).filter(User.email==email).first(): raise HTTPException(status_code=409,detail="A user with this email already exists")
    user=User(name=user_data.name.strip(),email=email,password=hash_password(user_data.password),role=normalize_role(user_data.role),status="active",must_change_password=False,photo_data=validate_photo(user_data.photo_data))
    db.add(user);db.commit();db.refresh(user);return user

@router.get("",response_model=list[UserResponse])
def list_users(current_user: User=Depends(require_admin),db: Session=Depends(get_db)):
    return db.query(User).order_by(User.id.asc()).all()

@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="You can only view your own user account")
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.put("/{user_id}",response_model=UserResponse)
def update_user(user_id:int,data:UserUpdate,current_user:User=Depends(require_admin),db:Session=Depends(get_db)):
    user=get_managed_user(user_id,db);email=str(data.email).strip().lower()
    duplicate=db.query(User).filter(User.email==email,User.id!=user_id).first()
    if duplicate: raise HTTPException(status_code=409,detail="A user with this email already exists")
    new_role=data.role.strip().lower()
    if new_role!=user.role:
        assigned_teacher=db.query(Student).filter(Student.teacher_id==user.id).first()
        assigned_parent=db.query(Student).filter(Student.parent_id==user.id).first()
        if assigned_teacher or assigned_parent: raise HTTPException(status_code=409,detail="Remove this user's student assignments before changing the role")
    user.name=data.name.strip();user.email=email;user.role=new_role;user.photo_data=validate_photo(data.photo_data)
    db.commit();db.refresh(user);return user

@router.patch("/{user_id}/status",response_model=UserActionResponse)
def set_user_status(user_id:int,data:UserStatusUpdate,current_user:User=Depends(require_admin),db:Session=Depends(get_db)):
    user=get_managed_user(user_id,db);user.status=data.status;db.commit();db.refresh(user)
    return {"message":f"Account {data.status}","user":user}

@router.patch("/{user_id}/reset-password",response_model=UserActionResponse)
def reset_user_password(user_id:int,data:AdminPasswordReset,current_user:User=Depends(require_admin),db:Session=Depends(get_db)):
    user=get_managed_user(user_id,db);user.password=hash_password(data.new_password);user.must_change_password=True;user.status="active"
    db.commit();db.refresh(user)
    return {"message":"Password reset. The user must change it after signing in","user":user}

@router.delete("/{user_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id:int,current_user:User=Depends(require_admin),db:Session=Depends(get_db)):
    user=get_managed_user(user_id,db)
    checks=[
        db.query(Student).filter((Student.teacher_id==user.id)|(Student.parent_id==user.id)).first(),
        db.query(Attendance).filter(Attendance.recorded_by==user.id).first(),
        db.query(IqraProgress).filter(IqraProgress.recorded_by==user.id).first(),
        db.query(QuranProgress).filter(QuranProgress.recorded_by==user.id).first(),
        db.query(Memorization).filter(Memorization.recorded_by==user.id).first(),
        db.query(TeacherNote).filter(TeacherNote.recorded_by==user.id).first(),
    ]
    if any(checks): raise HTTPException(status_code=409,detail="This account has student assignments or historical records. Deactivate it instead")
    db.delete(user);db.commit();return Response(status_code=status.HTTP_204_NO_CONTENT)
