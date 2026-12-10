# -*- coding: utf-8 -*-

import logging
import pytest
from unittest.mock import patch
from bastion import config, cors

def test_cors_config_happy_path():
    # Mocking
    with patch('bastion.config.load_config') as mock_config:
        mock_config.return_value = {
            'cors': {
                'allowed_origins': ['http://localhost:8080', 'https://example.com']
            }
        }
        # Testing
        allowed_origins = cors.get_allowed_origins()
        assert allowed_origins == ['http://localhost:8080', 'https://example.com']

def test_cors_config_failure_path():
    # Mocking
    with patch('bastion.config.load_config') as mock_config:
        mock_config.return_value = {
            'cors': {
                'allowed_origins': 'not-a-list'
            }
        }
        # Testing
        with pytest.raises(config.ConfigError):
            cors.get_allowed_origins()
