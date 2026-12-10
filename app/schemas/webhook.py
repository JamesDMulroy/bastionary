from pydantic import BaseModel


class WebhookRegisterParams(BaseModel):
    url: str
    secret: str
    events: list[str]


class WebhookDeleteParams(BaseModel):
    endpoint_id: str


class WebhookDeliveriesParams(BaseModel):
    endpoint_id: str | None = None
    limit: int = 100


class WebhookQueueProcessParams(BaseModel):
    limit: int = 100


class WebhookQueueStatsParams(BaseModel):
    pass
