"""
from pydantic import BaseModel
from enum import Enum

class OfflineLicenseRequest(BaseModel):
    name: str
    version: str

class OfflineLicenseResponse(BaseModel):
    status: str
    message: str
    license: OfflineLicenseRequest

class OfflineLicenseConfig:
    class LicenseType(Enum):
        PRODUCTION = "production"
        DEVELOPMENT = "development"
        
    type: LicenseType
    expires_at: int
    key: str
"""
