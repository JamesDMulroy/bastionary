# -*- coding: utf-8 -*-

# Bastionary module mock factory

from unittest.mock import patch
import numpy as np

def mock_get_user_input():
    return "mock_user_input.txt"

def mock_get_bastion_data():
    return "mock_bastion_data.csv"

def mock_get_bastion_config():
    return "mock_bastion_config.json"

def mock_get_bastion_api_data():
    return "mock_bastion_api_data.csv"

def mock_get_bastion_api_config():
    return "mock_bastion_api_config.json"

def mock_get_bastion_api_key():
    return "mock_bastion_api_key"

def mock_get_bastion_api_url():
    return "https://mock_bastion_api.com/api/v1/endpoint"

def mock_get_bastion_api_auth():
    return "mock_bastion_api_auth"

def mock_get_bastion_api_auth_header():
    return "mock_bastion_api_auth_header"
