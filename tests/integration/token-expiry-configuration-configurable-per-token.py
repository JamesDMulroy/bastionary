# -*- coding: utf-8 -*-

import pytest
import json
import datetime
import os
import tempfile

from bastionary import Client

def test_token_expiry_configurable():
    with tempfile.TemporaryDirectory() as temp:
        token_expiry_config = {
            "token1": {"expiry_window": 5, "expiry_time": "2024-02-28T00:00:00Z"}
        }
        client = Client("https://my-bastion-addr", temp, token_expiry_config)
        token = client.authenticate("token1")
        assert client.is_valid(token) == True

def test_token_expiry_default():
    with tempfile.TemporaryDirectory() as temp:
        token = Client("https://my-bastion-addr", temp)
        with pytest.raises(Exception):
            client.authenticate("token1")
            assert client.is_valid("token1") == False
