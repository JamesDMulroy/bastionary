from pydantic import BaseModel, BaseSettings

class Request(BaseModel):
    id: int
    type: str
    data: str

class Response(BaseModel):
    id: int
    type: str
    data: str

class Config(BaseSettings):
    port: int = 8080
    debug: bool = False
