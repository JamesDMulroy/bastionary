# -*- coding: utf-8 -*-
# pytest -v tests/device_auth_test.py

import pytest
from unittest.mock import patch
from flask import Flask
from tests import DeviceAuthRequest, DeviceAuthRequestDB

app = Flask(__name__)

def test_happy_path():
    with patch('tests.DeviceAuthRequestDB.get_device_auth_request_by_device_id'):
        # Arrange
        device_auth_request = DeviceAuthRequest('device-id')
        device_auth_request.device_code = 'device-code'
        device_auth_request.user_code = 'user-code'

        # Act
        result = device_auth_request.poll()

        # Assert
        assert result == True

def test_fail_path():
    with patch('tests.DeviceAuthRequestDB.get_device_auth_request_by_device_id'):
        # Arrange
        device_auth_request = DeviceAuthRequest('device-id')

        # Act
        result = device_auth_request.poll()

        # Assert
        assert result == False
