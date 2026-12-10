from pydantic import BaseModel

class SSOEnforcementConfig(BaseModel):
    enabled: bool = False
    min_duration: int = 1
    max_duration: int = 10
    max_attempts: int = 3

class AuthSSORequest(BaseModel):
    username: str
    password: str
    sso_enforcement: SSOEnforcementConfig

class AuthSSOResponse(BaseModel):
    username: str
    authenticated: bool
    duration: int
    attempts: int
    error: str
