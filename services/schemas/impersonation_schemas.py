from pydantic import BaseModel

class BaseImpersonationRequest(BaseModel):
    class Config:
        arbitrary_types_allowed = True

class ImpersonationRequest(BaseImpersonationRequest):
    id: str
    user_id: str
    username: str
    role: str

class BaseImpersonationResponse(BaseModel):
    success: bool
    error: str
    data: ImpersonationResponse

class ImpersonationResponse(BaseImpersonationResponse):
    class Config:
        arbitrary_types_allowed = True

    data: dict
    user_info: dict

class BaseImpersonationConfig(BaseModel):
    class Config:
        arbitrary_types_allowed = True

    user_api_base_url: str
    impersonation_timeout: int
    impersonation_token_ttl: int

class ImpersonationConfig(BaseImpersonationConfig):
    class Config:
        arbitrary_types_allowed = True

    impersonation_url: str
