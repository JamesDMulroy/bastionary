from pydantic import BaseModel
from typing import List, Optional

class TrustedDeviceRequest(BaseModel):
    id: str
    name: str
    ip_address: str
    port: int
    description: str

class TrustedDeviceResponse(BaseModel):
    id: str
    name: str
    ip_address: str
    port: int
    description: str
    created_at: datetime
    updated_at: datetime

class TrustedDevicesConfig(BaseModel):
    device_list: List[TrustedDeviceResponse]
    page: int
    limit: int
    sort_by: Optional[str]
    sort_dir: Optional[str]
    search: Optional[str]
    filter: Optional[dict]
