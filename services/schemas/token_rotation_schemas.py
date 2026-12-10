# This file contains the Pydantic schema definitions for the `token_rotation` module

from pydantic import BaseModel
from typing import Optional

class RotationConfig(BaseModel):
    user: str
    rotation: str
    secret: str

class RotationResponse(BaseModel):
    data: Optional[str]
    error: Optional[str]

class RotateRequest(BaseModel):
    user: str
    secret: str
    rotation: str
    force: Optional[bool]

class RotateResponse(BaseModel):
    data: str
    error: str
