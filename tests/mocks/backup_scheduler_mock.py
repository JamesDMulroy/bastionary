"""
import random
from typing: typing
from dataclasses import dataclass

@dataclass
class Backup:
    id: int
    timestamp: int
    size: int
    status: str

@dataclass
class BackupSchedule:
    id: int
    backups: list[Backup]

def create_backup(id: int, timestamp: int, size: int, status: str) -> Backup:
    return Backup(id, timestamp, size, status)

def create_backup_schedule(id: int, backups: list[Backup]) -> BackupSchedule:
    return BackupSchedule(id, backups)

def get_random_backup() -> Backup:
    return create_backup(
        random.randint(1, 100),
        random.randint(1, 1000),
        random.randint(1, 100),
        random.choice(['success', 'failed', 'pending'])
    )

def get_backup_schedule() -> BackupSchedule:
    return create_backup_schedule(
        random.randint(1, 100),
        [get_random_backup() for _ in range(10)]
    )
"""
