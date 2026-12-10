# Base request and response classes
from pydantic import BaseSchema, BaseModel

class RoleRequest(BaseSchema):
    class Config:
        anystr = True
    role = str
    parent_role = str
    level = int

class RoleResponse(BaseModel):
    class Config:
        anystr = True
    role = str
    parent_role = str
    level = int
    id = int
    description = str
    created_at = str
    updated_at = str

class RoleConfig(BaseModel):
    class Config:
        anystr = True
    role_hierarchy = list[RoleRequest]
