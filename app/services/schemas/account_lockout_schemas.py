from pydantic import BaseModel

class Request(BaseModel):
    id: int
    username: str
    token: str
    timestamp: int
    type: str

class Response(BaseModel):
    code: int
    msg: str
    data: dict

class AccountLockoutConfig(BaseModel):
    username: str
    lockout_time: int
