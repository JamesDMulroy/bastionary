# pylint: disable=invalid-name

from __future__ import annotations
from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str

class UserContext(BaseModel):
    user_id: int

class LoginResponse(BaseModel):
    token: str
    user: UserContext

class LoginConfig(BaseModel):
    login_url: str
    token_expiration: int
    token_type: str
