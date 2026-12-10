"""Pydantic schemas for SERVICE.* commands."""
from typing import Optional
from pydantic import BaseModel


class ServiceRegisterParams(BaseModel):
    name: str
    port: Optional[int] = None
    health_endpoint: Optional[str] = None
    start_cmd: Optional[str] = None
    version: Optional[str] = None
    dependencies: list[str] = []


class ServiceUnregisterParams(BaseModel):
    name: str


class ServiceGetParams(BaseModel):
    name: str


class ServiceStartParams(BaseModel):
    name: str


class ServiceStopParams(BaseModel):
    name: str


class ServiceRestartParams(BaseModel):
    name: str


class ServiceStatusParams(BaseModel):
    name: str


class ServiceHealthParams(BaseModel):
    name: str


class ServiceLogsParams(BaseModel):
    name: str
    lines: int = 50


class ServiceConfigSetParams(BaseModel):
    service_name: str
    key: str
    value: str


class ServiceConfigGetParams(BaseModel):
    service_name: str
    key: str


class ServiceConfigListParams(BaseModel):
    service_name: str


class ServiceDepsCheckParams(BaseModel):
    name: str


class ServiceStackDefineParams(BaseModel):
    stack_name: str
    services: list[str]


class ServiceStartStackParams(BaseModel):
    stack_name: str


class ServiceStopStackParams(BaseModel):
    stack_name: str


class ServiceVersionPinParams(BaseModel):
    name: str
    version: str


class ServiceRollbackParams(BaseModel):
    name: str


# ── Resource limits ─────────────────────────────────────────────────────────

class ServiceResourceSetParams(BaseModel):
    name: str
    cpu_shares: Optional[int] = None
    memory_mb: Optional[int] = None
    max_open_files: Optional[int] = None


# ── Rolling / blue-green / canary ─────────────────────────────────────────

class ServiceUpdateRollingParams(BaseModel):
    name: str
    new_cmd: str
    batch_size: int = 1


class ServiceUpdateBluegreenParams(BaseModel):
    name: str
    blue_cmd: Optional[str] = None
    green_cmd: Optional[str] = None


class ServiceCanaryParams(BaseModel):
    name: str
    weight: int  # 0-100


# ── Service discovery ───────────────────────────────────────────────────────

class ServiceDiscoverRegisterParams(BaseModel):
    name: str
    host: str
    port: Optional[int] = None
    metadata: Optional[dict] = None


class ServiceDiscoverLookupParams(BaseModel):
    name: str


class ServiceDiscoverDeregisterParams(BaseModel):
    name: str


# ── Service mesh ────────────────────────────────────────────────────────────

class ServiceMeshEnableParams(BaseModel):
    name: str
    sidecar_config: Optional[dict] = None


class ServiceMeshDisableParams(BaseModel):
    name: str


# ── Load balancer ───────────────────────────────────────────────────────────

class ServiceLbSetParams(BaseModel):
    name: str
    algorithm: str  # round-robin | least-conn | ip-hash


# ── Secrets ─────────────────────────────────────────────────────────────────

class SecretRotateParams(BaseModel):
    service_name: str


class SecretLeaseParams(BaseModel):
    service_name: str
    key: str
    ttl_seconds: int


class SecretAuditParams(BaseModel):
    service_name: Optional[str] = None
    key: Optional[str] = None
    limit: int = 100


# ── Certs ────────────────────────────────────────────────────────────────────

class CertIssueParams(BaseModel):
    domain: str
    use_acme: bool = False
    contact_email: Optional[str] = None
    auto_renew: bool = True


class CertRenewParams(BaseModel):
    domain: str


# ── Network ──────────────────────────────────────────────────────────────────

class NetworkCreateParams(BaseModel):
    name: str
    cidr: Optional[str] = None
    metadata: Optional[dict] = None


class NetworkDeleteParams(BaseModel):
    name: str


# ── Health dashboard / log aggregate / config template ─────────────────────

class HealthDashboardParams(BaseModel):
    pass


class LogAggregateParams(BaseModel):
    names: list[str]
    lines: int = 50


class ConfigTemplateParams(BaseModel):
    service_name: str
    template: str


# ── Backup / restore ────────────────────────────────────────────────────────

class BackupServiceParams(BaseModel):
    service_name: str
    name: str


class RestoreServiceParams(BaseModel):
    backup_id: str
