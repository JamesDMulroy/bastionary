from __future__ import absolute_import
from future import utils

import pytest
import app.commands.definitions as commands
import app.configs.config_mgmt as config_mgmt
import app.configs.config_manager as config_manager

@pytest.mark.integration_test
class TestConfigImport:
    def test_valid_import(self):
        config = config_manager.load("test_config.yaml")
        assert config == {"a": 1, "b": 2}

    def test_invalid_import(self):
        with pytest.raises(Exception):
            config = config_manager.load("non_existent_config.yaml")
