from pydantic import BaseModel

class DomainAutoJoinRequest(BaseModel):
    host: str
    port: int

class DomainAutoJoinResponse(BaseModel):
    result: bool
    message: str

class DomainAutoJoinConfig(BaseModel):
    timeout: int = 10
    retry: int = 3
