"""
from pydantic import BaseModel
from pydantic import Field
from typing import Optional

class SessionLimitsConfig(BaseModel):
    enabled: bool = True
    max_concurrent_sessions: int = 100

class SessionLimitsRequest(BaseModel):
    user_id: int
    limits: SessionLimitsConfig

class SessionLimitsResponse(BaseModel):
    user_id: int
    limits: SessionLimitsConfig

class SessionLimits(BaseModel):
    id: int
    user_id: int
    limits: SessionLimitsConfig
    created_at: datetime
    modified_at: datetime
"""
