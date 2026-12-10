# tenant_lifecycle.py

from pydantic import BaseModel

class TenantLifecycleRequest(BaseModel):
    class Config:
        orm_include = ['id']
        json_exclusions = ['id']

    id: int
    name: str
    status: str

class TenantLifecycleResponse(BaseModel):
    class Config:
        orm_include = ['id']
        json_exclusions = ['id']

    id: int
    name: str
    status: str
    created_at: str
    updated_at: str

class TenantLifecycleConfig(BaseModel):
    class Config:
        orm_exclude = ['id']
        json_exclusions = ['id']

    id: int
    name: str
    status: str
    created_at: str
    updated_at: str
    tenant_id: int
    lifecycle_id: int
    lifecycle_status: str
