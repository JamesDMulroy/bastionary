from pydantic import BaseModel
from typing import List, Optional

class Request(BaseModel):
    name: str
    email: str

class Response(BaseModel):
    name: str
    email: str

class Config(BaseModel):
    enabled: bool = False

class ProgressiveProfile(BaseModel):
    name: Optional[str]
    email: Optional[str]
    configs: List[Config]
