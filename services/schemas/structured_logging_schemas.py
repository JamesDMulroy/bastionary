from pydantic import BaseModel, Field

class ConfigSchema(BaseModel):
    debug: bool = Field(default=False)
    enabled: bool = Field(default=True)

class RequestSchema(BaseModel):
    headers: dict[str, str]
    body: str
    config: ConfigSchema

class ResponseSchema(BaseModel):
    headers: dict[str, str]
    status: int
    body: str

class MessageLog(BaseModel):
    level: str
    timestamp: str
    message: str
    request: RequestSchema
    response: ResponseSchema
