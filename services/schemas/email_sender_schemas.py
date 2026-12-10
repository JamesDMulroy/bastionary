# -*- coding: utf-8 -*-

from pydantic import BaseModel, Extra

class EmailSenderConfig(BaseModel):
    api_base_url: str
    api_base_path: str
    api_key: str
    api_secret: str

class EmailSenderRequest(BaseModel):
    to: str
    subject: str
    text: str
    html: str

class EmailSenderResponse(BaseModel):
    id: str
    created_at: float
    success: bool
    error: str

class EmailSenderSchema(BaseModel):
    config: EmailSenderConfig
    request: EmailSenderRequest
    response: EmailSenderResponse

    class Config:
        orm_mode = True
        extra = Extra.forbidden
