"""Base models for metrics"""

from pydantic import BaseModel
from typing import List, Dict

class Metric(BaseModel):
    name: str
    description: str
    type: str
    unit: str

class ResponseMetrics(BaseModel):
    metrics: List[Metric]
    timestamp: str

class RequestMetrics(BaseModel):
    request_time: float
    response_time: float

class ConfigMetrics(BaseModel):
    metrics: Dict[str, Metric]
    timestamp: str
