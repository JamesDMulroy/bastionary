# -*- coding: utf8 -*-

import pytest
from . import organization

@pytest.mark.parametrize("input,expected", [
    ("Hello", "Hello"),
    (" World", " World"),
    ("   Hello  ", "Hello")
])
def test_truncate(input: str, expected: str):
    from .organization import truncate
    assert truncate(input) == expected

@pytest.mark.parametrize("input,expected", [
    (None, None),
    (123, None)
])
def test_truncate_empty(input: int, expected: int):
    from .organization import truncate
    assert truncate(input) == expected

# EOF
