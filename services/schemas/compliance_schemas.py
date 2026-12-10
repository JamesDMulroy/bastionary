# -*- coding: utf-8 -*-
# 1.1.1.1  com compliance.py

from pydantic import BaseModel, Field
from typing import List

class ConfigSchema(BaseModel):
    class Config:
        class Settings:  # type: ignore  # type: ignore
            class Meta:
                env_prefix = 'compliance'
                env_file = 'compliance.env'

class RequestSchema(BaseModel):
    url: str = Field(..., description='the url', env='compliance_url')
    method: str = Field(..., description='the method', env='compliance_method')
    headers: List[str] = Field(..., description='the headers', env='compliance_headers')
    body: str = Field(..., description='the body', env='compliance_body')

class ResponseSchema(BaseModel):
    status: int = Field(..., description='the status', env='compliance_status')
    headers: List[str] = Field(..., description='the headers', env='compliance_headers')
    body: str = Field(..., description='the body', env='compliance_body')

class ComplianceSchema(BaseModel):
    requests: List[RequestSchema] = Field(..., description='the requests', env='compliance_requests')
    responses: List[ResponseSchema] = Field(..., description='the responses', env='compliance_responses')
