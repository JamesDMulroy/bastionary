# from typing import Optional
from pydantic import BaseModel
from pydantic import BaseConfig
from typing import Optional

class Config(BaseConfig):
    capitalize = False

class Request(BaseModel):
    class Config(Config):
        pass
    id: Optional[str]
    name: str
    domain: str
    description: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]
    user: Optional[User]

class User(BaseModel):
    class Config(Config):
        pass
    id: Optional[int]
    name: str
    username: str

class Response(BaseModel):
    class Config(Config):
        pass
    id: Optional[int]
    status: str
    message: Optional[str]
    data: Optional[dict]
    errors: Optional[dict]
