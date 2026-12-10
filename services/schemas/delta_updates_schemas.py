from pydantic import BaseModel

# DeltaUpdate schema
class DeltaUpdate(BaseModel):
    id: str
    update_id: int
    data: dict

# DeltaUpdates schema
class DeltaUpdates(BaseModel):
    updates: list[DeltaUpdate]
    last_update_id: int

# DeltaUpdateConfig schema
class DeltaUpdateConfig(BaseModel):
    max_updates: int

# Config schema
class Config(BaseModel):
    delta_update_class: type = DeltaUpdate
    max_updates: int

# Base DeltaUpdate schema
class BaseDeltaUpdate(BaseModel):
    id: str
    update_id: int
    data: dict

# UpdateRequest schema
class UpdateRequest(BaseModel):
    updates: list[BaseDeltaUpdate]

# UpdateResponse schema
class UpdateResponse(BaseModel):
    updates: list[BaseDeltaUpdate]

# DeltaUpdateSet schema
class DeltaUpdateSet(BaseModel):
    updates: list[DeltaUpdate]
