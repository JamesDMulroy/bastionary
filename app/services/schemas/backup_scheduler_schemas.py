# import pydantic
from enum import Enum

from typing import Optional

class BackupStateEnum(Enum):
    STARTED = 1  # Started
    DONE = 2  # Completed

class BaseRequestSchema(pydantic.BaseModel):
    type: str

    class Config:
        allow_population_by_field_name = True

    def get_type(self) -> str:
        return self.type

class BackupRequestSchema(BaseRequestSchema):
    backup_id: int  # Unique backup identifier
    state: BackupStateEnum
    timestamp: int  # Time in seconds since epoch
    path: str  # Backup path
    config: dict  # Backup configuration

    class Config:
        allow_population_by_field_name = True

class BackupResponseSchema(BaseRequestSchema):
    backup_id: int  # Unique backup identifier
    status: str  # Backup status
    state: BackupStateEnum
    timestamp: int  # Time in seconds since epoch

class ConfigSchema(pydantic.BaseModel):
    backup: Optional[dict]  # Backup configuration dictionary
