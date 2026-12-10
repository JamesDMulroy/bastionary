import pytest
from . import backup_scheduler

def test_happy_path():
    bs = backup_scheduler.BackupScheduler()
    bs.add_backup("path/to/file1")
    bs.add_backup("path/to/file2")
    assert bs.schedule_backups() == ["path/to/file1", "path/to/file2"]

def test_no_backups():
    bs = backup_scheduler.BackupScheduler()
    assert bs.schedule_backups() == []

def test_non_existent_path():
    with pytest.raises(FileNotFoundError):
        bs = backup_scheduler.BackupScheduler()
        bs.add_backup("/this/path/does/not/exist")
