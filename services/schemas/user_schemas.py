# -*- coding: utf-8 -*-
"""
Bastionary Module: user
"""

from pydantic import BaseModel
from typing import List, Optional

class UserRequest(BaseModel):
    id: Optional[int]
    username: str
    email: str

class UserResponse(BaseModel):
    id: Optional[int]
    username: str
    email: str
    name: str

class UserConfig(BaseModel):
    username: str
    password: str
    role: str

class UsersRequest(BaseModel):
    username: str
    password: str
    users: List[UserRequest]
