# from pydantic import BaseModel
from pydantic import BaseModel

class GuestAuthRequest(BaseModel):
    auth_token: str
    username: str

class GuestAuthResponse(BaseModel):
    success: bool
    token: str
    user_id: str

class GuestAuthConfig(BaseModel):
    auth_endpoint: str
    auth_token_expiration: int
    auth_token_secret: str
    auth_username: str
    auth_password: str
