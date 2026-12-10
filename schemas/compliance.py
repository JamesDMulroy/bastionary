from pydantic import BaseModel, Field


class AuditStreamCreateParams(BaseModel):
    name: str
    sink_type: str = "http"
    target_url: str | None = None
    secret: str | None = None
    event_types: list[str] | None = None
    active: bool = True
    timeout_ms: int = Field(default=5000, ge=500, le=60000)


class AuditStreamDeleteParams(BaseModel):
    name: str


class AuditStreamTestParams(BaseModel):
    name: str


class AuditVerifyIntegrityParams(BaseModel):
    limit: int | None = Field(default=None, ge=1, le=100000)


class DpaCreateParams(BaseModel):
    version: str
    title: str
    content: str
    subprocessor_summary: dict | None = None
    active: bool = True


class DpaAcceptParams(BaseModel):
    version: str
    team_id: str | None = None


class DpaAcceptanceListParams(BaseModel):
    team_id: str | None = None
    user_id: str | None = None


class ComplianceSetStatusParams(BaseModel):
    framework: str
    status: str
    operator_acknowledged: bool = False
    notes: str | None = None
