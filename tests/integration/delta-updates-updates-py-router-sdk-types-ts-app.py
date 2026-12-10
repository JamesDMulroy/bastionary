import sys
import os
import pytest
import shutil
from tests.conftest import *  # noqa: C0301
from tests.integration.conftest import *  # noqa: C0301
import app.definitions
import app.commands
import app.definitions
import app.commands
import os
import sys
from tests.integration.conftest import test_update
import sdk_types  # noqa: C0301

def test_update_success():
    # Arrange
    os.environ['BASTIONARY_ENV_VAR'] = 'test_value'
    os.environ['BASTIONARY_ENV_VAR2'] = 'test_value2'

    # Act
    command = app.commands.update()

    # Assert
    assert isinstance(command, app.definitions.Command)

    # teardown
    del os.environ['BASTIONARY_ENV_VAR']
    del os.environ['BASTIONARY_ENV_VAR2']

def test_update_missing_update_function():
    # Arrange
    os.environ['BASTIONARY_ENV_VAR'] = 'test_value'
    os.environ['BASTIONARY_ENV_VAR2'] = 'test_value2'
    os.environ['BASTIONARY_FEATURES'] = 'delta_updates'

    # Act
    with pytest.raises(app.definitions.FeatureError):
        command = app.commands.update()

    # teardown
    del os.environ['BASTIONARY_ENV_VAR']
    del os.environ['BASTIONARY_ENV_VAR2']
    del os.environ['BASTIONARY_FEATURES']
