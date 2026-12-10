"""
import pytest

import numpy as np

def test_registrations_hooks_auth_hooks_success():
    from ..services.auth_hooks import AuthHooksService

    auth_hooks_service = AuthHooksService()

    def test_hook():
        return {"allow": True}

    def test_registrations_hook():
        return test_hook()

    registrations = {"id": "123", "user_id": "456", "data": "hello world"}
    result = auth_hooks_service.pre_register(registrations, test_registrations_hook)
    assert result == True

def test_registrations_hooks_auth_hooks_failure():
    from ..services.auth_hooks import AuthHooksService

    auth_hooks_service = AuthHooksService()

    def test_hook():
        return {"allow": False}

    def test_registrations_hook():
        return test_hook()

    registrations = {"id": "123", "user_id": "456", "data": "hello world"}
    result = auth_hooks_service.pre_register(registrations, test_registrations_hook)
    assert result == False
"""
