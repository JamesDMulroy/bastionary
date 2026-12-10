"""
# Schema definitions for Bastionary module 'delegated_admin'

from pydantic import BaseModel, Field

class AuthRequest(BaseModel):
    username: str
    password: str

class AdminToken(BaseModel):
    token: str
    user: str

class Config(BaseModel):
    admin_token_ttl: int
    admin_password: str

class DelegatedAdminRequest(BaseModel):
    admin_token: str
    username: str
    config: Config
"""
class AdminTokenResponse(BaseModel):
    token: str
    user: str
