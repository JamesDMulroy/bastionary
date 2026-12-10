from pydantic import BaseModel, BaseSettings
from typing import List, Any

class MFAConfig(BaseSettings):
    class Config:
        env_var_prefix = 'MFA_'

class MFARawConfig(BaseSettings):
    class Config:
        env_var_prefix = 'MFA_'

class MFARawRequest(BaseModel):
    user_id: str
    mfa_type: str
    mfa_id: str
    raw_data: List[Any]
    mfa_code: str

class MFAResponse(BaseModel):
    status: int
    message: str
    raw_data: MFARawRequest
