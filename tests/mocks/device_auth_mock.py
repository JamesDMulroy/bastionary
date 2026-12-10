"""
# factory.py
"""
from __future__ import absolute_import
from __future__ import division

from bastion.device_auth import DeviceAuth

import random
import uuid

def device_auth_factory():
    """
    Creates a mock device auth object.
    """
    return DeviceAuth(
        auth_id='mock_auth_id',
        auth_key='mock_auth_key',
        auth_version='1.0.0',
        created_at='2022-01-01 12:00:00',
        expires_at='2022-01-01 13:00:00',
        issued_at='2022-01-01 12:00:00',
        jti='mock_jti',
        name='mock_name',
        org_id='mock_org_id',
        realm='mock_realm',
        role='mock_role',
        username='mock_username'
    )

def mock_device_auth():
    """
    Mocks a device auth object.
    """
    auth = device_auth_factory()
    auth.auth_version = '1.0.0'
    return auth
