"""
from pydantic import BaseModel, BaseModel
from typing import List, Optional

class PushNotification(BaseModel):
    id: int
    name: str
    description: str
    url: str

class PushNotificationRequest(BaseModel):
    id: int
    name: str
    description: str
    url: str
    enabled: bool

class PushNotificationResponse(BaseModel):
    id: int
    name: str
    description: str
    url: str
    enabled: bool
    error: Optional[str]
"""

class PushNotificationConfig(BaseModel):
    api_base_url: str
    enabled: bool
    notification_type: str
    notification_id: int
    timeout: float
