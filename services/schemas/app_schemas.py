"""
# app.py

from pydantic import BaseModel, Field

from typing import Optional, List

class Response(BaseModel):
    status: int
    body: str

class Request(BaseModel):
    id: str
    method: str
    url: str
    headers: Optional[Dict[str, str]]

class Config(BaseModel):
    db_url: str
    db_username: str
    db_password: str
    db_name: str
    db_host: str

class AppConfig(BaseModel):
    debug: bool = Field(False)
    port: int = Field(80)
    response: Response
    request: Request
    config: Config
"""
