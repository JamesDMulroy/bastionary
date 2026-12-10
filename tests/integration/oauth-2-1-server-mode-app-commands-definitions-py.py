# test_definitions.py
from __future__ import print_function

import pytest
import app.commands.definitions

def test_definitions_happy_path():
    definitions = app.commands.definitions.get_definitions()
    assert isinstance(definitions, dict)
    assert definitions['scopes'] == ['user', 'admin', 'server']

def test_definitions_no_internet_failure():
    with pytest.raises(ConnectionError):
        app.commands.definitions.get_definitions()
