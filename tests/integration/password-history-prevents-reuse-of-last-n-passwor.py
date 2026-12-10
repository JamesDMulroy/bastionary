# -*- coding: utf-8 -*-
from app import models, util

def test_password_history():
    user = models.User()
    user.add_password('old_password')
    user.add_password('old_password')
    user.add_password('old_password')
    user.add_password('old_password', last_uses_limit=1)
    assert len(user.passwords) == 5
    assert user.passwords[0] == 'old_password'
    assert user.passwords[1] == 'old_password'
    assert user.passwords[2] == 'old_password'
    assert user.passwords[3] == 'old_password'
    assert user.passwords[4] == 'old_password'

def test_password_history_limit_exceeded():
    user = models.User()
    user.add_password('old_password')
    user.add_password('old_password')
    user.add_password('old_password')
    user.add_password('old_password')
    user.add_password('old_password')
    assert len(user.passwords) == 5
    assert user.passwords[0] == 'old_password'
    assert user.passwords[1] == 'old_password'
    assert user.passwords[2] == 'old_password'
    assert user.passwords[3] == 'old_password'
    assert user.passwords[4] == 'old_password'
    assert user.last_password_use_count == 1
