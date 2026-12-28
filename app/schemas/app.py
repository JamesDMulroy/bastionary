from datetime import datetime

from pydantic import BaseModel, field_validator


class AppOut(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None = None
    redirect_urls: list[str] | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AppRegisterParams(BaseModel):
    name: str
    slug: str | None = None
    description: str | None = None
    redirect_urls: list[str] | None = None


class AppUpdateParams(BaseModel):
    app_id: str
    name: str | None = None
    description: str | None = None
    redirect_urls: list[str] | None = None


class AppDeleteParams(BaseModel):
    app_id: str


class AppGetParams(BaseModel):
    app_id: str | None = None
    slug: str | None = None


class AppRotateKeyParams(BaseModel):
    app_id: str


class InstallOut(BaseModel):
    id: str
    app_id: str
    team_id: str
    installed_by: str
    config: dict | None = None
    is_active: bool
    installed_at: datetime
    app_name: str | None = None

    model_config = {"from_attributes": True}


class InstallAddParams(BaseModel):
    app_id: str
    team_id: str
    config: dict | None = None


class InstallRemoveParams(BaseModel):
    app_id: str
    team_id: str


class InstallListParams(BaseModel):
    team_id: str


class InstallUpdateConfigParams(BaseModel):
    app_id: str
    team_id: str
    config: dict


class ApiKeyOut(BaseModel):
    id: str
    name: str
    key_prefix: str
    scopes: list[str]
    created_at: datetime
    expires_at: datetime | None = None
    last_used_at: datetime | None = None
    is_active: bool
    team_id: str | None = None

    model_config = {"from_attributes": True}


class ApiKeyCreateParams(BaseModel):
    name: str
    scopes: list[str] = []
    team_id: str | None = None
    expires_in_days: int | None = None

    @field_validator("scopes")
    @classmethod
    def _known_scopes(cls, v: list[str]) -> list[str]:
        from services.api_key_scopes import MAX_SCOPES, unknown_scopes
        if len(v) > MAX_SCOPES:
            raise ValueError(f"at most {MAX_SCOPES} scopes")
        bad = unknown_scopes(v)
        if bad:
            raise ValueError("unknown scope: " + ", ".join(sorted(set(bad))[:5]))
        return list(dict.fromkeys(v))


class ApiKeyRevokeParams(BaseModel):
    key_id: str


class ApiKeyListParams(BaseModel):
    team_id: str | None = None
    page: int = 1
    per_page: int = 50


class AuditListParams(BaseModel):
    team_id: str | None = None
    user_id: str | None = None
    command: str | None = None
    result: str | None = None
    page: int = 1
    per_page: int = 50


class AuditExportParams(BaseModel):
    team_id: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    format: str = "json"
