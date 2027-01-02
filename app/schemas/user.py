from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserOut(BaseModel):
    id: str
    email: str
    username: str
    display_name: str | None = None
    avatar_url: str | None = None
    is_active: bool
    is_superadmin: bool
    email_verified: bool
    mfa_enabled: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateParams(BaseModel):
    display_name: str | None = None
    avatar_url: str | None = None
    username: str | None = None
    email: EmailStr | None = None
    # Required only when ``email`` changes.
    current_password: str | None = None


class ChangePasswordParams(BaseModel):
    current_password: str
    new_password: str


class UserSearchParams(BaseModel):
    query: str
    page: int = Field(1, ge=1)
    per_page: int = Field(20, ge=1, le=200)


class UserGetParams(BaseModel):
    user_id: str


class UserDeleteParams(BaseModel):
    user_id: str


class UserSetActiveParams(BaseModel):
    user_id: str
    active: bool
