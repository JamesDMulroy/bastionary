# -*- coding: utf-8

from pydantic import BaseModel

class WebhookRequest(BaseModel):
    idempotency_uuid: str

class WebhookEvent(BaseModel):
    idempotency_id: str

class WebhookEventRequest(BaseModel):
    event: WebhookEvent

class WebhookResponse(BaseModel):
    type: str
    idempotency_id: str
    result: int

class WebhookConfig(BaseModel):
    idempotency_prefix: str
    idempotency_version: str
    idempotency_expiration_window_seconds: int
    idempotency_max_attempts: int
