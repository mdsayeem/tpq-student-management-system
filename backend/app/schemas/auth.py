from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

class CurrentUserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    status: str
    must_change_password: bool
    model_config = ConfigDict(from_attributes=True)

class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=6, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)
    confirm_password: str = Field(min_length=8, max_length=72)
    @model_validator(mode="after")
    def validate_passwords(self):
        if self.new_password != self.confirm_password:
            raise ValueError("New passwords do not match")
        if self.current_password == self.new_password:
            raise ValueError("New password must be different")
        return self

class MessageResponse(BaseModel):
    message: str
