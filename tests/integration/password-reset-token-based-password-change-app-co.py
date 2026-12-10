# -*- coding: utf-8 -*-
import pytest

from app import app, commands

def test_password_reset_happy_path():
    # given
    user = commands.User.create('test@example.com', 'testuser', '123456')

    # when/then
    response = commands.password_reset('123456', '123456', user)
    assert response == 200
    assert user.check_password('123456') == True

def test_password_reset_failure_path():
    # given
    user = commands.User.create('test@example.com', 'testuser', 'wrongpassword')

    # when
    response = commands.password_reset('wrongpassword', 'wrongpassword', user)

    # then
    assert response == 403
    assert user.check_password('123456') == False
