from pydantic import BaseModel

class SessionAlert(BaseModel):
    id: int
    timestamp: int
    level: int
    message: str
    details: str

class SessionAlertSummary(BaseModel):
    session_id: int
    count: int

class SessionAlertFilter(BaseModel):
    session_id: int
    alert_level: int

class AlertFilterConfig(BaseModel):
    enabled: bool
    session_filters: List[SessionAlertFilter]
