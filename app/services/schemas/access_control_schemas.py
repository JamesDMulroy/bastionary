from pydantic import BaseModel
from typing import Dict, Optional

class BaseRequest(BaseModel):
    class Config:
        use_json: bool = True

class AccessControlRequest(BaseRequest):
    class Config:
        frozen = True

    class ConfigSchemaExtra:
        class Extra:
            ignore_extras: bool = True

    id: int
    resource_id: Optional[int]
    user_id: Optional[int]
    action: str
    user: Optional[str]
    scope: Optional[str]
    method: Optional[str]
    timestamp: str
    origin: str
    ip: Optional[str]
    user_agent: Optional[str]
    headers: Optional[Dict[str, str]]
    query: Optional[Dict[str, str]]

    class Config:
        strict = True

class BaseResponse(BaseRequest):
    class Config:
        frozen = True

    access_control_result: Optional[Dict[str, str]] # access_control_result can be one of:
            # access_allowed | access_denied | access_not_required | access_not_allowed | access_invalid

class ConfigSchemaExtra:
    class Extra:
        ignore_extras: bool = True

class BaseResponseSchemaExtra(ConfigSchemaExtra):
    pass

class AccessControlResponse(BaseResponse):
    class Config:
        strict = True

    class ConfigSchemaExtra(BaseResponseSchemaExtra):
        pass

class AccessControlConfig(BaseRequest):
    class ConfigSchemaExtra:
        class Extra:
            ignore_extras: bool = True

    resource_id: Optional[int]
    scope: Optional[str]
    action: Optional[str]

class AccessControlConfigSchemaExtra:
    class Extra:
        ignore_extras: bool = True

class AccessControlConfigSchemaExtra(AccessControlConfigSchemaExtra):
    pass
