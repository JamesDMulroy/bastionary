"""
import base64
import typing

from pydantic import BaseModel, Field

class Request(BaseModel):
    id: str
    user: str
    data: str

class Response(BaseModel):
    status: int
    message: str

class Config(BaseModel):
    api_key: str
    secret: str
    token: str

class ConfigResponse(BaseModel):
    config: Config
    status: int
    message: str
"""
