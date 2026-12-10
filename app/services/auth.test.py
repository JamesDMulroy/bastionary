from __future__ import division

import numpy as np

from ..bastion import auth
from ..tests.util import mock_user, mock_user_manager

def test_happy_path():
    user = mock_user("user123")
    manager = mock_user("manager")
    assert auth.is_authenticated(user, manager)

def test_unauthenticated_user():
    user = mock_user("user123")
    assert not auth.is_authenticated(user, None)

def test_unauthenticated_manager():
    manager = mock_user("manager")
    assert not auth.is_authenticated(None, manager)
