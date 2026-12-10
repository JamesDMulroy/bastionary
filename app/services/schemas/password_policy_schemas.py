from pydantic import BaseModel
from typing import Optional

class PasswordPolicyConfig(BaseModel):
    min_length: Optional[int]
    max_length: Optional[int]
    min_uppercase: Optional[bool]
    min_digit: Optional[bool]
    min_symbol: Optional[bool]
    min_special: Optional[bool]

class PasswordPolicyResponse(BaseModel):
    policy: PasswordPolicyConfig
    valid: bool

class PasswordPolicyRequest(BaseModel):
    password: str
    policy: PasswordPolicyConfig
    status: Optional[str]
