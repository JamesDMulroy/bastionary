# In-memory cache for backup info
from pydantic import BaseModel, Field

class BackupInfo(BaseModel):
    id: str
    created_at: float
    finished_at: float
    status: str
    user: str

class BackupConfig(BaseModel):
    id: str = Field(..., default=None)
    name: str
    description: str = Field(..., default=None)
    type: str

class BackupSchedule(BaseModel):
    id: str = Field(..., default=None)
    config: BackupConfig
    next_backup_at: float = Field(..., default=None)

class BackupRequest(BaseModel):
    schedule_id: str
    config: BackupConfig
