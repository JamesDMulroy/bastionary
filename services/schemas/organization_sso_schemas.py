from pydantic import BaseModel
from typing import List, Dict

class OrganizationSSOConfig(BaseModel):
    enabled: bool
    provider: str

class OrganizationSSOResponse(BaseModel):
    data: Dict[str, List[str]]

class OrganizationSSORequest(BaseModel):
    organization_id: int
    sso_config: OrganizationSSOConfig
