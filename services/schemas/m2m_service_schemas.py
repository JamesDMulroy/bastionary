# -*- coding: utf-8 -*-

from pydantic import BaseModel

class ServiceRequest(BaseModel):
    id: str
    name: str

class ServiceInfo(BaseModel):
    id: str
    name: str
    version: str
    description: str

class ServiceConfig(BaseModel):
    service_id: str
    endpoint: str
    auth: str
    timeout: int = 30
    retry: int = 5

class M2MSchema(BaseModel):
    request: ServiceRequest
    info: ServiceInfo
    config: ServiceConfig
