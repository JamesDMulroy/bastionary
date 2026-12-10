from pydantic import BaseModel

class AuthRequest(BaseModel):
    username: str
    password: str
    client_id: str

class AuthResponse(BaseModel):
    access_token: str
    expires_in: int
    token_type: str

class AuthConfig(BaseModel):
    token_url: str
    client_id: str
    client_secret: str
