# schema.py
from pydantic import BaseModel

class EnterpriseConnectionRequest(BaseModel):
    user_id: str
    password: str
    host: str
    port: int
    database: str

class EnterpriseConnectionResponse(BaseModel):
    user_id: str
    user: dict
    host: str
    port: int
    database: str

class EnterpriseConfig(BaseModel):
    enterprise_connections: list[EnterpriseConnectionRequest]
