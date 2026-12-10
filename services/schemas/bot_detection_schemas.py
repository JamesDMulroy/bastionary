# -*- coding: utf-8

from pydantic import BaseModel

class BotDetectionRequest(BaseModel):
    class Config:
        arbitrary_types_allowed = True
    user_id: int
    user_input: str
    input_type: str

class BotDetectionResponse(BaseModel):
    class Config:
        arbitrary_types_allowed = True
    detected: bool
    detected_type: str
    confidence: float

class BotDetectionConfig(BaseModel):
    class Config:
        arbitrary_types_allowed = True
    model_url: str
    model_version: str
    min_confidence: float
    max_confidence: float
