"""
from typing:  # type: ignore
from pydantic import BaseModel, Field
from enum import Enum

class Request(BaseModel):
    app_id: str
    user_id: str
    scope: str

class Response(BaseModel):
    status: int
    message: str

class Config(BaseModel):
    app_id: str
    user_id: str
    entitlements: list[dict[str, str]]
    
class Entitlement(BaseModel):
    id: int
    app_id: str
    user_id: str
    scope: str
    granted: bool
    expires_at: int
    issued_at: int
    revoked_at: int
"""
