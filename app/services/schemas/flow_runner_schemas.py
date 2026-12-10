# pylint: disable=C0113
# pylint: disable=C0203

from pydantic import BaseModel
from typing import Optional, List

class FlowRequest(BaseModel):
    flow_id: int
    name: str
    description: Optional[str]
    tags: List[str]
    inputs: List[str]
    outputs: List[str]
    start_date: str
    end_date: str
    status: str
    created_by: str
    created_at: str
    updated_by: str
    updated_at: str
    version: float

class FlowResponse(BaseModel):
    flow_id: int
    status: str
    updated_at: str
    updated_by: str

class FlowConfig(BaseModel):
    flow_id: int
    name: str
    description: Optional[str]
    tags: List[str]
    start_date: str
    end_date: str
    status: str
    created_by: str
    created_at: str
    updated_by: str
    updated_at: str
    version: float

class FlowConfigResponse(BaseModel):
    config: FlowConfig
    flow_id: int
    status: str
    updated_at: str
