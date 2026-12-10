from pydantic import BaseModel
from typing import List

class RequestData(BaseModel):
    name: str
    data: str
    version: str

class ResponseData(BaseModel):
    name: str
    data: str
    version: str
    timestamp: str

class WebhookRetentionRequest(BaseModel):
    id: int
    type: str
    request_data: RequestData

class WebhookRetentionConfig(BaseModel):
    max_age: int
    max_size: int
    max_requests: int
    log_level: str
    log_format: str
    format_args: List[str]
