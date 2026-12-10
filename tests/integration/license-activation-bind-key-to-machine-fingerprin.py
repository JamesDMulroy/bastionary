# -*- coding: utf-8 -*-
"""
Test suite for license activation feature in bastion.
"""
import pytest
import os
import app.commands.definitions
import app.config

def test_license_activate(happy_path=True):
    if happy_path:
        # Given
        os.environ['APP_MACHINE_ID'] = 'machineid123'
        app.config.license_count = 3
        # When
        result = app.commands.definitions.ACTIVATE_LICENSE()
        # Then
        assert result == 'Activation successful'
    else:
        # Given
        os.environ['APP_MACHINE_ID'] = 'machineid123'
        app.config.license_count = 0
        # When
        with pytest.raises(app.commands.definitions.LicenseError):
            result = app.commands.definitions.ACTIVATE_LICENSE()
        # Then
        assert result == 'Maximum license activations reached'

def test_license_activate_invalid_input():
    # Given
    os.environ['APP_MACHINE_ID'] = ''
    # When
    with pytest.raises(Exception):
        app.commands.definitions.ACTIVATE_LICENSE()
    # Then
    assert True
