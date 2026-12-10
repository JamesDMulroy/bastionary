"""
from pydantic import BaseModel, Field

class GDPRConfig(BaseModel):
    class Config:
        extra = Field(extra=True, default="allow")
        arbitrary_types = Field(True)

class Request(GDPRConfig):
    class Config:
        orm_mode = Field(True)
        arbitrary_types = Field(True)

class Response(GDPRConfig):
    class Config:
        orm_mode = Field(True)
        arbitrary_types = Field(True)

class Error(GDPRConfig):
    class Config:
        orm_mode = Field(True)
        arbitrary_types = Field(True)
"""
