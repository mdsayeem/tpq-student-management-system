from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: str = Field(min_length=3, max_length=50)
    photo_data: str | None = Field(default=None, max_length=750000)

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)

class UserUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    role: str = Field(pattern="^(teacher|parent)$")
    photo_data: str | None = Field(default=None, max_length=750000)

class UserStatusUpdate(BaseModel):
    status: str = Field(pattern="^(active|inactive)$")

class AdminPasswordReset(BaseModel):
    new_password: str = Field(min_length=8, max_length=72)
    confirm_password: str = Field(min_length=8, max_length=72)
    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self

class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    status: str
    must_change_password: bool
    photo_data: str | None = None
    model_config = ConfigDict(from_attributes=True)

class UserActionResponse(BaseModel):
    message: str
    user: UserResponse | None = None
