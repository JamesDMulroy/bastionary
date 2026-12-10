"""
from pydantic import BaseModel, Field
from pydantic import validator
from typing import Any, List

class ScimGroupBase(BaseModel):
    name: str
    description: Optional[str]
    members: List[Any]

class ScimGroupResponse(ScimGroupBase):
    id: str
    schema_version: str

class ScimGroupRequest(ScimGroupBase):
    meta: Dict[str, Any]
    total_results: int
    resources: List[ScimGroup]
    resources_count: int
    sort_by: str
    filter_: str

class ScimGroupConfig(ScimGroupBase):
    filter: Optional[str]
    max_results: Optional[int]
    attributes: Optional[Dict[str, Any]]
    skip: Optional[List[str]]
"""
