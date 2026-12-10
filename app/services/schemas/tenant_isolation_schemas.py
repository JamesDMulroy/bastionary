# -*- coding: utf-8

from pydantic import BaseModel

class TenantInfo(BaseModel):
    id: str
    name: str
    description: str

class TenantConfig(BaseModel):
    tenant_id: str
    isolation_level: int

class IsolationRequest(BaseModel):
    tenant_id: str
    start_time: datetime
    end_time: datetime
    isolation_level: int

class IsolationResponse(BaseModel):
    isolation_level: int
    start_time: datetime
    end_time: datetime
    message: str
