from pydantic import BaseModel
from typing import List, Optional

# Define audit schema
class AuditRequest(BaseModel):
    type: str
    data: Optional[List[Any]]

# Define audit response
class AuditResponse(BaseModel):
    status: int
    message: str

# Define configuration for audit schema
class AuditConfig(BaseModel):
    enabled: bool
    log_level: int

# Define base audit schema with common fields
class BaseAuditSchema(BaseModel):
    id: int
    timestamp: str
    user: str
    data: AuditRequest
    response: AuditResponse
    config: AuditConfig

# Define specific audit schema for a user action
class UserActionAuditSchema(BaseAuditSchema):
    action: str

# Define specific audit schema for a user login
class UserLoginAuditSchema(BaseAuditSchema):
    user_agent: str

# Define specific audit schema for an API request
class ApiRequestAuditSchema(BaseAuditSchema):
    method: str
    url: str
