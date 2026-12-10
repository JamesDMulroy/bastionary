"""
from pydantic import BaseModel
from pydantic import Field

class AccountRecoveryRequest(BaseModel):
    username: str
    recovery_code: str
    recovery_challenge: str

class AccountRecoveryResponse(BaseModel):
    result: bool
    error: str

class AccountRecoveryConfig:
    username_length: int = 32
    recovery_code_length: int = 6
    recovery_challenge_length: int = 6
    recovery_code_expiration_time: int = 3600 # 1 hour in seconds
    recovery_code_retries: int = 5
    error_message: str = "Invalid recovery code"
"""
