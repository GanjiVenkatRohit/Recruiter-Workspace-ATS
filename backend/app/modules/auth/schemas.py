from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.modules.users.schemas import UserResponse


class RegisterRequest(BaseModel):
    """Recruiter signup payload."""

    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    organization_name: str | None = Field(default=None, max_length=150)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters")
        return cleaned

    @field_validator("organization_name")
    @classmethod
    def validate_org_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Password and confirm password do not match")
        return self


class LoginRequest(BaseModel):
    """Recruiter login payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class AuthSessionResponse(BaseModel):
    """Response returned on successful signup, login, or token refresh."""

    message: str
    user: UserResponse
