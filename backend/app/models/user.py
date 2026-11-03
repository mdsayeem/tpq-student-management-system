from sqlalchemy import Boolean, Column, Integer, String, Text
from app.database.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False, default="active", index=True)
    must_change_password = Column(Boolean, nullable=False, default=False)
    photo_data = Column(Text, nullable=True)
