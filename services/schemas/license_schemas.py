# License schema definition
from pydantic import BaseModel

# Base request model for license information
class LicenseRequest(BaseModel):
    id: str
    name: str
    type: str
    description: str

# Base response model for license information
class LicenseResponse(BaseModel):
    id: str
    name: str
    type: str
    description: str

# Base config model for license settings
class LicenseConfig(BaseModel):
    api_key: str
    default_license: str

# Extended config model for license settings with optional fields
class LicenseConfigExtended(LicenseConfig):
    api_key: str
    default_license: str
    additional_fields: List[str] = []
