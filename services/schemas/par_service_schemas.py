from pydantic import BaseModel
from typing import Optional

class Request(BaseModel):
    class Config:
        arbitrary_types_allowed = True
        json_extras = {"models": {"datetime": "datetime"}}

    id: Optional[str]
    data: Optional[str]
    timestamp: Optional[float]

class Response(BaseModel):
    class Config:
        arbitrary_types_allowed = True
        json_extras = {"models": {"datetime": "datetime"}}

    id: str
    result: str
    timestamp: Optional[float]

class Config(BaseModel):
    class Config:
        arbitrary_types_allowed = True
        json_extras = {"models": {"datetime": "datetime"}}
        env: str = "dev"
        timeout: float = 30

class Service(BaseModel):
    class Config:
        arbitrary_types_allowed = True
        json_extras = {"models": {"datetime": "datetime"}}
        timeout: float = 30
        service_url: str = "https://example.com/service/api/endpoint"

    id: str
    service: str = "par_service"
    config: Optional[Config]
