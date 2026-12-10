# -*- coding: utf-8 -*-

import pytest

from sdk.python.bastionary.client import Client
from sdk.python.bastionary.config import get_config

def test_get_client():
    config = get_config()
    client = Client(config)
    assert client is not None

def test_get_client_failure():
    class ConfigException(Exception):
        pass

    def get_config():
        raise ConfigException

    with pytest.raises(ConfigException):
        Client(get_config())
