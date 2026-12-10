# -*- coding: utf-8

import pytest

from app import definitions
from app import commands

def test_license_validate_valid():
    command = ['LICENSE.VALIDATE']
    result = commands.execute_command(command, {})
    assert result[0] == 'Success'
    assert result[1] == 'valid'

def test_license_validate_invalid_key():
    command = ['LICENSE.VALIDATE', '--key', ' invalid key']
    result = commands.execute_command(command, {})
    assert result[0] == 'Error'
    assert result[1] == 'Invalid license key'

def test_license_validate_invalid_fingerprint():
    command = ['LICENSE.VALIDATE', '--fingerprint', ' invalid fingerprint']
    result = commands.execute_command(command, {})
    assert result[0] == 'Error'
    assert result[1] == 'Invalid license fingerprint'

def test_license_validate_offline():
    command = ['LICENSE.VALIDATE', '--offline']
    result = commands.execute_command(command, {})
    assert result[0] == 'Offline'
    assert result[1] == 'grace period: 1 day'

def test_license_validate_invalid():
    command = ['LICENSE.VALIDATE', '--invalid-option']
    result = commands.execute_command(command, {})
    assert result[0] == 'Error'
    assert result[1] == 'Invalid option'
