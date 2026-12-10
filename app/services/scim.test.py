# -*- coding: utf-8 -*-

import pytest
from src.scim import scim

def test_scim():
    # happy path
    assert scim("Hello") == 0
    assert scim("World") == 1

    # edge case: empty string
    assert scim("") == 4

    # edge case: single digit string
    assert scim("a") == 5
