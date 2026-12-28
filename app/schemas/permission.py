from datetime import datetime

from pydantic import BaseModel


class RoleOut(BaseModel):
    id: str
    name: str
    description: str | None = None
    team_id: str | None = None
    is_system: bool
    created_at: datetime
    permissions: list[str] = []

    model_config = {"from_attributes": True}


class RoleCreateParams(BaseModel):
    name: str
    description: str | None = None
    team_id: str | None = None
    permission_codes: list[str] = []


class RoleUpdateParams(BaseModel):
    role_id: str
    name: str | None = None
    description: str | None = None
    permission_codes: list[str] | None = None


class RoleDeleteParams(BaseModel):
    role_id: str


class RoleGetParams(BaseModel):
    role_id: str


class RoleListParams(BaseModel):
    team_id: str | None = None
    page: int = 1
    per_page: int = 50


class PermissionOut(BaseModel):
    id: str
    code: str
    description: str | None = None
    category: str
    app_id: str | None = None

    model_config = {"from_attributes": True}


class AssignRoleParams(BaseModel):
    user_id: str
    role_id: str
    team_id: str | None = None


class RemoveRoleParams(BaseModel):
    user_id: str
    role_id: str
    team_id: str | None = None


class CheckPermParams(BaseModel):
    user_id: str
    permission_code: str
    team_id: str | None = None


class UserPermsOut(BaseModel):
    user_id: str
    permissions: list[str]
    roles: list[str]
    team_id: str | None = None


class ListPermsParams(BaseModel):
    category: str | None = None
    app_id: str | None = None
    page: int = 1
    per_page: int = 100


class UserPermsParams(BaseModel):
    user_id: str
    team_id: str | None = None
