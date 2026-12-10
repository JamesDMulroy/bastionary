"""bastion/password_expiry.py"""

from enum import Enum

from pydantic import BaseModel, validator


class PasswordExpiryStatus(Enum):
    """Password Expiry Statuses."""
    OK = 0
    EXPIRED = 1
    LOCKED = 2
    ERROR = 3

class PasswordExpiryConfig(BaseModel):
    """Config for Password Expiry."""

    password_expiry_days: int

class PasswordExpiryRequest(BaseModel):
    """Request for password expiry."""
    user: str
    password: str
    status: PasswordExpiryStatus

    @validator("status", pre=True)
    def _validate_status(cls, value):
        if value in PasswordExpiryStatus:
            return value
        raise ValueError("Invalid status")

class PasswordExpiryResponse(BaseModel):
    """Response for password expiry."""
    status: PasswordExpiryStatus
    expiry_date: str
    reason: str

    @validator("status", pre=True)
    def _validate_status(cls, value):
        if value in PasswordExpiryStatus:
            return value
        raise ValueError("Invalid status")
