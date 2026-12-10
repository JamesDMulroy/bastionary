# pylint: disable=no-exception-appended
from pydantic import BaseModel

class RequestUpdate(BaseModel):
    id: str
    version: str
    type: str
    message: str

class UpdateResponse(BaseModel):
    message: str
    status: bool

class UpdateConfig(BaseModel):
    batch_size: int
    batch_interval: int

class BatchUpdateRequest(BaseModel):
    updates: List[UpdateRequest]
