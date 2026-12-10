from pydantic import BaseModel
from typing import List

class ServiceManagerConfig(BaseModel):
    port: int
    host: str
    username: str
    password: str
    db_url: str

class ServiceManagerRequest(BaseModel):
    name: str
    description: str
    status: int

class ServiceManagerResponse(BaseModel):
    message: str
    services: List[ServiceManagerRequest]

class ServiceManagerResponseInner(ServiceManagerRequest):
    id: int
