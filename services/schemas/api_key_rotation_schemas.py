import pydantic.base_model
from typing import Dict

class RequestSchema(pydantic.base_model.BaseModel):
    name: str
    value: str

class ResponseSchema(pydantic.base_model.BaseModel):
    data: Dict[str, RequestSchema]
    metadata: Dict[str, int]

class ConfigSchema(pydantic.base_model.BaseModel):
    key: str
    algorithm: str
    rotation_time: int
    enabled: bool
