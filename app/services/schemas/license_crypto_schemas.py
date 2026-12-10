from pydantic import BaseModel
from enum import Enum

class LicenseType(Enum):
    RSA = "RSA"
    RSA2048 = "RSA2048"
    RSA4096 = "RSA4096"
    RSA4096_SHA256 = "RSA4096_SHA256"

class LicenseConfig(BaseModel):
    type: str

class Key(BaseModel):
    id: str
    license: LicenseType
    created_at: datetime

class LicenseConfig(BaseModel):
    type: LicenseType
    keys: list[Key]

class GetLicenseRequest(BaseModel):
    id: int
    license_type: LicenseType

class GetLicenseResponse(BaseModel):
    license: LicenseConfig
