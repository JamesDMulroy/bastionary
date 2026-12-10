"""
from pydantic import BaseModel, Field
from typing import Optional

class MFAEnrollmentReminderRequest(BaseModel):
    name: str

class MFAEnrollmentReminderResponse(BaseModel):
    name: str

class MFAEnrollmentReminderConfig(BaseModel):
    reminder_interval: int
    reminder_count: int
    reminder_message: str
    enabled: bool
    name: str
    timezone: str
    reminder_time: str
    timezone_offset: Optional[str]
    reminder_type: str
    remind_before: int
    remind_after: int
    remind_at: str
    remind_uses_server_time: bool
    reminder_time_offset: Optional[int]
    reminder_time_format: Optional[str]
    reminder_days: Optional[int]
    remind_days: Optional[int]
    reminder_time_zone: Optional[str]
    reminder_uses_server_time: Optional[bool]
    remind_uses_server_time: Optional[bool]
    remind_before: Optional[int]
    reminder_time: Optional[str]
    reminder_before: Optional[int]
    remind_at: Optional[str]
    remind_after: Optional[int]
    reminder_after: Optional[int]
    reminder_time_zone: Optional[int]
    remind_time: Optional[int]
    remind_uses_server_time: Optional[int]
    reminder_days: Optional[bool]
"""
