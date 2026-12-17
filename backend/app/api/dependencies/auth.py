from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session
from app.core.security import decode_access_token
from app.database.dependencies import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate authentication credentials", headers={"WWW-Authenticate":"Bearer"})
    try:
        claims = decode_access_token(token)
        subject = claims.get("sub")
        if subject is None: raise error
        user_id = int(subject)
    except (InvalidTokenError, ValueError, TypeError):
        raise error
    user = db.query(User).filter(User.id == user_id).first()
    if user is None: raise error
    import hashlib
    if claims.get("pwd") != hashlib.sha256(user.password.encode()).hexdigest()[:16]:
        raise error
    if user.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is inactive. Contact an administrator")
    return user
