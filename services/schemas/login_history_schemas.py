from pydantic import BaseModel

class LoginHistory(BaseModel):
    class Config:
        arbitrary_types_allowed = True

    user_id: int
    timestamp: int
    user_agent: str
    login_time: int

class LoginRequest(BaseModel):
    user_id: int
    timestamp: int
    user_agent: str

class LoginResponse(BaseModel):
    user_id: int
    timestamp: int
    user_agent: str
    message: str

class LoginConfig(BaseModel):
    login_history_size: int
    max_log_time: int
    log_format: str
    log_path: str
    user_agent: str
    log_format: str
    log_level: int
    log_file: str
    log_type: str
