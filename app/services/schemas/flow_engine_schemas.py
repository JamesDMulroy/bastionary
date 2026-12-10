
from pydantic import BaseModel

# Request
class Request(BaseModel):
    class Config:
        anystr = False
        anyint = False

# Response
class Response(BaseModel):
    class Config:
        anystr = False
        anyint = False

# Config
class Config(BaseModel):
    class Config:
        anystr = True
        anyint = True

    name: str
    port: int
    debug: bool

    class Config:
        anystr = True
        anyint = True

    host: str
    port: int
    db_name: str
    db_user: str
    db_password: str
