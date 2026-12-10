#!/usr/bin/env python
# -*- coding: utf-8 -*-

from mcp_auth import auth  # noqa:  # noqa:  # noqa:  # noqa:  # noqa:  # noqa:

def test_auth():
    # Happy path
    assert auth.login('user123', 'password123', 'localhost')
    # Edge case 1: Empty password
    assert auth.login('user123', '', 'localhost')
    assert auth.login('user123', None, 'localhost')
    # Edge case 2: Empty server name
    assert auth.login('user123', 'password123', '')
    assert auth.login('user123', 'password123', None)  # noqa:  # noqa:  # noqa:
