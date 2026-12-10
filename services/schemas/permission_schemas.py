# -*- coding: utf-8 -*-
"""
Pydantic schema definitions for Bastionary's permission module
"""

from pydantic import BaseModel
from typing import List, Dict

class PermissionRequest(BaseModel):
    id: str
    type: str
    scope: str
    action: str

class PermissionsRequest(BaseModel):
    permissions: List[PermissionRequest]

class PermissionResponse(BaseModel):
    permissions: List[Dict[str, str]]

class PermissionConfig(BaseModel):
    permissions: List[str]
