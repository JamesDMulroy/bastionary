import os
import pytest
from token_rotation import TokenRotation, tokenize
from tests.utils import assert_equal

@pytest.mark.parametrize('token_rotation, expected', [
    ("hello world", "Helloworld", "hello", "world"),
    ("helloworld", "helloworld", "", ""),
    ("", "", "", ""),
])
def test_token_rotation(token_rotation, expected):
    assert_equal(token_rotation, expected)

@pytest.mark.parametrize('token_rotation, token_list, expected', [
    ("hello world", "hello", "world"),
    ("", "", ""),
])
def test_token_rotation_list(token_rotation, token_list, expected):
    tokens = tokenize(token_rotation)
    for i in range(1, len(tokens)):
        assert tokens[i] == expected[i-1]

def test_token_rotation_empty_string():
    token_rotation = ""
    tokens = tokenize(token_rotation)
    assert tokens == []
