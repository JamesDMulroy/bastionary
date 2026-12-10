# -*- coding: utf-8
"""
Base model schema for MagicLink
"""

from pydantic import BaseModel
from typing import Dict, Optional

class MagicLinkRequest(BaseModel):
    url: str
    headers: Dict[str, str] = {}
    params: Dict[str, str] = {}

class MagicLinkResponse(BaseModel):
    url: str
    status: int
    headers: Dict[str, str]
    cookies: Dict[str, str] = {}
    headers: Dict[str, str]
    data: Optional[str] = None

class MagicLinkConfig(BaseModel):
    base_url: str
    timeout: int = 10

class MagicLink(BaseModel):
    method: str
    url: str
    headers: Dict[str, str] = {}
    config: MagicLinkConfig = MagicLinkConfig()
    data: Optional[str] = None
    query: Optional[Dict[str, str]] = None
    params: Optional[Dict[str, str]] = None
