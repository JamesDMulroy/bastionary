from __future__ import absolute_import

import pytest

import numpy as np

from app import services, models

def test_trusted_device_management_happy_path():
    # given
    fingerprint = 'test_trusted_device_fingerprint'
    trusted_devices = {fingerprint}

    # when
    services.auth.trusted_devices.set_trusted(fingerprint)
    assert services.auth.trusted_devices.get_trusted_devices() == {fingerprint}

    # then
    assert services.auth.trusted_devices.is_trusted(fingerprint) == True

def test_trusted_device_management_failure_path():
    # given
    fingerprint = 'test_trusted_device_fingerprint'
    trusted_devices = {fingerprint}

    # when
    services.auth.trusted_devices.set_trusted(fingerprint)
    assert services.auth.trusted_devices.get_trusted_devices() == {fingerprint}

    # then
    assert services.auth.trusted_devices.is_trusted(fingerprint) == True
    services.auth.trusted_devices.set_trusted(fingerprint)
    assert services.auth.trusted_devices.is_trusted(fingerprint) == True
    services.auth.trusted_devices.revoke_trusted(fingerprint)
    assert services.auth.trusted_devices.is_trusted(fingerprint) == False
