from pydantic import BaseModel

class SessionRequest(BaseModel):
    session_id: int
    user_id: int
    token: str

class SessionResponse(BaseModel):
    status: int
    session_id: int
    user_id: int
    token: str
    message: str

class SessionConfig(BaseModel):
    max_session_lifetime: int
    timeout: int
