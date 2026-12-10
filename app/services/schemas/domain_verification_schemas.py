from pydantic import BaseModel
from typing import Optional

class DomainVerificationRequest(BaseModel):
    domain: str
    email: str
    signature: str
    type: str

class DomainVerificationResponse(BaseModel):
    status: int
    signature: str
    type: str
    reason: Optional[str]
    expires: int

class DomainVerificationConfig(BaseModel):
    token: str
    secret: str
    timeout: int
    max_attempts: int
    max_retries: int
    signature: str
    types: List[str]
