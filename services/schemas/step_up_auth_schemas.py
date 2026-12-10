# from pydantic import BaseModel
# from pydantic import validator as _validate

from pydantic import BaseModel

class LoginRequest(BaseModel):
    auth_type: str  # type: ignore
    username: str
    password: str
    client_id: str
    client_secret: str

class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int

class Config:
    login_base_url: str
    login_scope: str

class AuthRequest(BaseModel):
    config: Config
    data: LoginRequest
