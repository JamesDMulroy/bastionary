# -*- coding: utf-8 -*-

from pydantic import BaseModel, Field
from typing import List

class SessionRequest(BaseModel):
    name: str
    description: str
    data: List[str] = Field(...)

class SessionResponse(BaseModel):
    name: str
    description: str
    data: List[str]

class SessionConfig(BaseModel):
    max_concurrency: int
    timeout: int
    max_duration: int
    session_name: str
    session_description: str
    data: List[str] = Field(allow_none=True)
