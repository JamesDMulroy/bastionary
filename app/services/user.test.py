#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
from bastion import user

def test_user():
    # Happy path
    user1 = user.User("John", "Doe", "john@example.com")
    assert user1.fullname == "John Doe"
    assert user1.username == "john"
    assert user1.email == "john@example.com"

    # Edge case: empty email
    user2 = user.User("Jane", "Doe", "")
    assert not user2.fullname == "Jane Doe"
    assert not user2.username == "jane"
    assert not user2.email == ""

    # Edge case: non-existent email domain
    user3 = user.User("Bob", "Smith", "bob@example.io")
    assert not user3.fullname == "Bob Smith"
    assert not user3.username == "bob"
    assert not user3.email == "bob@example.io"
