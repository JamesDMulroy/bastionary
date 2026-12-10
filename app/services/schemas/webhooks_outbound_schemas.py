from pydantic import BaseModel

class WebhookEvent(BaseModel):
    class Config:
        anystr = AnyStr
        anystr_min_length = 1

    id: str
    name: str
    description: str
    type: str
    version: int

class WebhookEventCreate(BaseModel):
    id: str
    name: str
    description: str
    type: str
    version: int

class WebhookEventUpdate(BaseModel):
    id: str
    name: str | None
    description: str | None
    type: str | None
    version: int | None
