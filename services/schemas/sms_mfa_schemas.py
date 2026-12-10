# -*- coding: utf-8 -*-

from pydantic import BaseModel, Field

class SMSRequest(BaseModel):
    type: str
    phone_number: str
    client_id: str
    client_secret: str
    scope: list[str]
    response_format: str
    headers: dict[str, str] = Field(alias='headers', default_factory=dict[str, str])
    request_id: str
    timestamp: int
    signature: str

class SMSSuccessResponse(BaseModel):
    type: str
    response: str
    timestamp: int
    signature: str
    status: int
    request_id: str

class SMSFailureResponse(BaseModel):
    type: str
    response: str
    timestamp: int
    signature: str
    status: int
    request_id: str
    reason: str

class SMSSchema(BaseModel):
    request: SMSRequest
    success: SMSSuccessResponse
    failure: SMSFailureResponse
