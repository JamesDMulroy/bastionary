from pydantic import BaseModel


class RetentionPurgeParams(BaseModel):
    audit_days: int = 90
    session_days: int = 60


class RetentionStatsParams(BaseModel):
    pass
