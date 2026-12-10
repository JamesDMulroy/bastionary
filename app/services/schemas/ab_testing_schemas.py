from __future__ import annotations
from pydantic import BaseModel, Field

class Config(BaseModel):
    name: str = Field(..., description="Name of the ab_testing module")
    enabled: bool = Field(True, description="Whether the ab_testing module is enabled")
    interval: int = Field(0, description="Interval in seconds to run AB testing")

class Response(BaseModel):
    id: str
    name: str

class Request(BaseModel):
    id: str
    name: str
    config: Config

class ResponseWithConfig(BaseModel):
    response: Response
    config: Config
