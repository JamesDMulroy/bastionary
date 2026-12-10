# -*- coding: utf-8 -*-

import pytest
from datetime import datetime

def test_backup_service():
    from bastion import Backup, Stack, Config, Service

    # Create backup service
    backup_service = Backup(
        id="backup1",
        name="backup1",
        service_type="backup-service",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        deleted_at=None,
        config={
            "key": "value",
            "key2": "value2"
        },
        stacks=[Stack(
            id="stack1",
            name="stack1",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            deleted_at=None,
            config={
                "key": "value",
                "key2": "value2"
            }
        )]
    )

    # Create backup service object with same id
    backup_service_copy = Backup(
        id="backup1",
        name="backup1",
        service_type="backup-service",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        deleted_at=None,
        config={
            "key": "value",
            "key2": "value2"
        },
        stacks=[Stack(
            id="stack1",
            name="stack1",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            deleted_at=None,
            config={
                "key": "value",
                "key2": "value2"
            }
        )]
    )

    # Test equality of two backup service objects
    assert backup_service == backup_service_copy

def test_backup_service_failure():
    from bastion import Backup

    # Create backup service with different id
    backup_service = Backup(
        id="backup2",
        name="backup1",
        service_type="backup-service",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        deleted_at=None,
        config={
            "key": "value",
            "key2": "value2"
        },
        stacks=[Stack(
            id="stack1",
            name="stack1",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            deleted_at=None,
            config={
                "key": "value",
                "key2": "value2"
            }
        )]
    )

    # Test equality of two backup service objects with different id
    assert backup_service != backup_service
