"""
from pydantic import BaseModel

class Config(BaseModel):
    log_level: str
    log_format: str

class Request(BaseModel):
    id: int
    config: Config
    data: dict

class Response(BaseModel):
    id: int
    config: Config
    data: dict
    result: str

class Audit(BaseModel):
    id: int
    request: Request
    response: Response
"""
