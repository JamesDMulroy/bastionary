# from __future__ import annotations
from pydantic import BaseModel

class WebhookRequest(BaseModel):
    id: str
    name: str
    url: str
    method: str
    body: str

class WebhookResponse(BaseModel):
    id: str
    name: str
    url: str
    method: str
    body: str

class WebhookConfig(BaseModel):
    api_key: str
    headers: dict
    timeout: int
    method: str
    url: str
    body: dict
    auth: dict
