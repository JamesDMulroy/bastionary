from pydantic import BaseModel

class SessionAnalyticsBase(BaseModel):
    """
    Base schema for SessionAnalytics data
    """

    user_id: int
    start_time: float
    end_time: float
    total_time: float
    session_length: float

class UserAnalytics(BaseModel):
    """
    User analytics for SessionAnalytics data
    """
    user_id: int
    average_session_time: float
    average_session_length: float
    total_time_spend: float
    total_sessions: int

class SessionAnalyticsResponse(BaseModel):
    """
    Response schema for SessionAnalytics data
    """
    success: bool
    message: str
    data: SessionAnalytics
    errors: list
    user_analytics: UserAnalytics

class SessionAnalyticsRequest(BaseModel):
    """
    Request schema for SessionAnalytics data
    """
    user_id: int
    start_time: float
    end_time: float
    total_time: float
    session_length: float
