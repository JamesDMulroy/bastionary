from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator

_VALID_INVITE_ROLES = {"admin", "member", "viewer"}
_VALID_UPDATE_ROLES = {"admin", "member", "viewer"}


class TeamOut(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None = None
    owner_id: str
    plan: str
    max_members: int
    settings: dict | None = None
    created_at: datetime
    updated_at: datetime
    member_count: int = 0

    model_config = {"from_attributes": True}


class TeamCreateParams(BaseModel):
    name: str
    slug: str | None = None  # auto-generated if not provided
    description: str | None = None
    plan: str = "free"
    max_members: int = 5

    @field_validator("name")
    @classmethod
    def _check_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be empty")
        if len(v) > 128:
            raise ValueError("name must be 128 characters or fewer")
        return v

    @field_validator("max_members")
    @classmethod
    def _check_max_members(cls, v: int) -> int:
        if v < 1:
            raise ValueError("max_members must be at least 1")
        return v


class TeamUpdateParams(BaseModel):
    team_id: str
    name: str | None = None
    description: str | None = None
    plan: str | None = None
    max_members: int | None = None
    settings: dict | None = None


class TeamGetParams(BaseModel):
    team_id: str | None = None
    slug: str | None = None


class TeamDeleteParams(BaseModel):
    team_id: str


class MemberOut(BaseModel):
    id: str
    team_id: str
    user_id: str
    role: str
    joined_at: datetime
    user_email: str | None = None
    user_display_name: str | None = None

    model_config = {"from_attributes": True}


class InviteParams(BaseModel):
    team_id: str
    email: EmailStr
    role: str = "member"

    @field_validator("role")
    @classmethod
    def _check_role(cls, v: str) -> str:
        if v not in _VALID_INVITE_ROLES:
            raise ValueError(f"role must be one of {sorted(_VALID_INVITE_ROLES)}")
        return v


class AcceptInviteParams(BaseModel):
    token: str


class UpdateMemberRoleParams(BaseModel):
    team_id: str
    user_id: str
    role: str  # admin, member, viewer (owner is protected)

    @field_validator("role")
    @classmethod
    def _check_role(cls, v: str) -> str:
        if v not in _VALID_UPDATE_ROLES:
            raise ValueError(f"role must be one of {sorted(_VALID_UPDATE_ROLES)}")
        return v


class RemoveMemberParams(BaseModel):
    team_id: str
    user_id: str


class ListMembersParams(BaseModel):
    team_id: str
    page: int = 1
    per_page: int = 50
