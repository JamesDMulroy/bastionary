# -*- coding: utf-8 -*-

import pytest
import app.commands.definitions as definitions
from app.commands import AdminUserToggle

def test_admin_user_toggle_success():
    toggle = AdminUserToggle(definitions.User('admin'))
    assert toggle.activate() == definitions.User.ACTIVATE_STATUS
    assert toggle.deactivate() == definitions.User.DEACTIVATE_STATUS

def test_admin_user_toggle_invalid_input():
    with pytest.raises(ValueError):
        toggle = AdminUserToggle(definitions.User('non-admin'))
        toggle.activate()
