from pydantic import BaseModel, BaseConfig
from enum import Enum

class LicenseType(str, Enum):
    MIT = 'MIT'
    Apache = 'Apache'
    BSD = 'BSD'
    GPL = 'GPL'

class LicenseTransferConfig(BaseConfig):
    class Config:
        arbitrary_types: dict
        license: LicenseType
        license_name: str

class LicenseTransferRequest(BaseModel):
    license: LicenseType
    license_name: str
    description: str
    owner: str
    project_name: str

class LicenseTransferResponse(BaseModel):
    license: LicenseType
    license_name: str
    description: str
    owner: str
    project_name: str
    url: str
    transferred: bool
    transferred_at: datetime
