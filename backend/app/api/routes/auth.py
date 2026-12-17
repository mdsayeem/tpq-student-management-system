from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.api.dependencies.auth import get_current_user
from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES
from app.core.security import create_access_token, hash_password, verify_password
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, CurrentUserResponse, LoginRequest, MessageResponse, TokenResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])

def authenticate_user(email: str, password: str, db: Session) -> User:
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if user is None or not verify_password(password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password", headers={"WWW-Authenticate":"Bearer"})
    if user.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is inactive. Contact an administrator")
    return user

def generate_token_response(user: User) -> TokenResponse:
    token = create_access_token(subject=str(user.id), additional_claims={"role":user.role,"pwd":__import__("hashlib").sha256(user.password.encode()).hexdigest()[:16]})
    return TokenResponse(access_token=token, token_type="bearer", expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60)

@router.post("/login", response_model=TokenResponse)
def login_with_json(login_data: LoginRequest, db: Session = Depends(get_db)):
    return generate_token_response(authenticate_user(str(login_data.email), login_data.password, db))

@router.post("/token", response_model=TokenResponse)
def login_for_swagger(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    return generate_token_response(authenticate_user(form_data.username, form_data.password, db))

@router.get("/me", response_model=CurrentUserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/change-password", response_model=MessageResponse)
def change_password(data: ChangePasswordRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(data.current_password, current_user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    current_user.password = hash_password(data.new_password)
    current_user.must_change_password = False
    db.commit()
    return {"message":"Password changed successfully. Please sign in again"}
