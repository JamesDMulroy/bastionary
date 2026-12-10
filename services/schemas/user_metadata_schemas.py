# User metadata information

from pydantic import BaseModel
from typing import Optional

class UserMetaRequest(BaseModel):
    """
    Request to get user metadata.
    
    """
    id: Optional[int] = None
    username: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    avatar: Optional[str] = None

class UserMetaResponse(BaseModel):
    """
    Response for user metadata.
    
    """
    id: int
    username: str
    name: str
    email: str
    avatar: str

class UserMetaConfig(BaseModel):
    """
    Configuration for user metadata.
    
    """
    fields: Optional[List[str]] = None
    default_fields: Optional[List[str]] = None

class UserMetaConfigRequest(BaseModel):
    """
    Request to get user metadata configuration.
    
    """
    fields: Optional[List[str]] = None
