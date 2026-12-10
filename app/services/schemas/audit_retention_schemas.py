"""
from pydantic import BaseModel, Field, validator, validator_type
from pydantic import BaseConfig, BaseSchema

class AuditRetentionConfig(BaseConfig):
    class Config:
        orm_reusable_export = True

class AuditRetentionRequest(BaseModel):
    user_id: int
    retention: int
    created_at: datetime
    updated_at: datetime

class AuditRetentionResponse(BaseModel):
    code: int
    message: str

class AuditRetention(BaseModel):
    request: AuditRetentionRequest = Field(..., alias='request')
    response: AuditRetentionResponse = Field(..., alias='response')
"""
