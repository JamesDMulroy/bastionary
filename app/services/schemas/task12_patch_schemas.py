from pydantic import BaseModel

# Request model
class GetConfigRequest(BaseModel):
    name: str

# Response model
class GetConfigResponse(BaseModel):
    config: dict
    errors: list[str]

# Config model
class Config(BaseModel):
    foo: int
    bar: str

# Patch model
class PatchConfigRequest(BaseModel):
    config: Config

# Patch response model
class PatchConfigResponse(BaseModel):
    config: Config
    errors: list[str]
