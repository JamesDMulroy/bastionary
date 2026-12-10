# test_bastionary.py
from __future__ import print_function
import pytest
import sys
import os

# test_bastionary.py
from . import testutil

def test_generate_public_key_credentials_request_options():
    options = {
        'user_id': 'foo',
        'user_name': 'bar',
    }
    result = bastionary.generate_public_key_credentials_request_options(options)

    assert result == {
        'user_id': 'foo',
        'user_name': 'bar',
    }

def test_generate_public_key_credentials_request_options_bad_input():
    options = {
        'user_id': 'foo',
        'user_name': None,
    }
    with pytest.raises(KeyError):
        bastionary.generate_public_key_credentials_request_options(options)
