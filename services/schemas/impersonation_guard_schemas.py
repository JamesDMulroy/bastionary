# -*- coding: utf-8 -*-

from typing import Optional

class ImpersonationGuardRequest(BaseModel):
    class Config:
        arbitrary_types_allowed = True
    user_id: str
    token: str
    target_user_id: str

class ImpersonationGuardResponse(BaseModel):
    class Config:
        arbitrary_types_allowed = True
    status: int
    error: Optional[str]

class ImpersonationGuardConfig(BaseModel):
    class Config:
        arbitrary_types_allowed = True
    max_age: int
    token_ttl: int
    allowed_ips: List[str]
