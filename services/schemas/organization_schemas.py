"""
from pydantic import BaseModel
from typing import Optional

class OrganizationRequest(BaseModel):
    name: str
    description: Optional[str]
    website: Optional[str]
    location: Optional[str]

class Organization(BaseModel):
    id: int
    name: str
    description: str
    website: str
    location: str
    created_at: float
    updated_at: float

class OrganizationSummary(BaseModel):
    id: int
    name: str
    description: str
    website: str
    location: str
    created_at: float
    updated_at: float

class OrganizationConfig(BaseModel):
    name: Optional[str]
    description: Optional[str]
    website: Optional[str]
    location: Optional[str]
    max_results: Optional[int]
    offset: Optional[int]
"""
