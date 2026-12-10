"""
import numpy as np
from typing import List, Dict

def mock_backup_config() -> Dict:
    return {
        "backup": {
            "dir": "/path/to/backup/dir",
            "file": "/path/to/backup/file"
        }
    }

def mock_backup_data() -> List:
    return [
        {"id": 1, "data": "some data 1"},
        {"id": 2, "data": "some data 2"},
        {"id": 3, "data": "some data 3"}
    ]

def mock_bastion_backup_data() -> Dict:
    return {
        "backup": [
            {"id": 1, "data": "some data 1", "type": "file"},
            {"id": 2, "data": "some data 2", "type": "file"},
            {"id": 3, "data": "some data 3", "type": "dir"}
        ]
    }
"""

def factory_bastion_backup_data(bastion_backup_config: Dict = None) -> Dict:
    if bastion_backup_config is None:
        bastion_backup_config = mock_bastion_backup_data()
    
    return {
        "backup_config": bastion_backup_config,
        "backup_data": mock_bastion_backup_data()
    }
