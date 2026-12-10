import pytest
import os
from tests.integration.conftest import run_bastionary
from app import commands

def test_auto_generated_sdk_success():
    command = 'generate --service=example --name=sdk'
    run_bastionary(command)

def test_auto_generated_sdk_failure():
    command = 'generate --service=non_existent_service --name=sdk'
    with pytest.raises(SystemExit) as e:
        run_bastionary(command)
    assert e.type == SystemExit
    assert 'No service found' in e.value
