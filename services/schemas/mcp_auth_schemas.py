

from pydantic import BaseModel

class User(BaseModel):
    username: str
    password: str

class AuthRequest(BaseModel):
    user: User

class AuthResponse(BaseModel):
    status: str
    user: User
    access_token: str

class Config(BaseModel):
    auth_endpoint: str
    username: str
    password: str
    auth_token: str
