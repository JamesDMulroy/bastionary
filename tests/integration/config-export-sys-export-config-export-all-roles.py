"""
import json
import pytest
import os
import sys
import shutil
import subprocess
from unittest.mock import Mock
from bastion import config_manager
from bastion import config_mgmt
from bastion import util
from bastion import sys_export
from bastion import auth

def setup_config_file(tmp_dir):
    config_dir = os.path.join(tmp_dir, 'config')

    def write_config_file(filename, data):
        with open(os.path.join(config_dir, filename), 'w') as f:
            json.dump(data, f)

    write_config_file('config.json', {'roles': ['admin', 'user']})
    write_config_file('permissions.json', {'admin': ['read', 'write'], 'user': ['read']})
    write_config_file('feature_flags.json', {'feature1': True, 'feature2': False})
    write_config_file('webhooks.json', {'hook1': 'endpoint1', 'hook2': 'endpoint2'})
    write_config_file('products.json', {'product1': 'description1', 'product2': 'description2'})
    write_config_file('auth_hooks.json', {'hook1': 'endpoint1'})

    return config_dir

def test_config_export_happy_path(tmp_path):
    config_dir = setup_config_file(tmp_path)
    sys_export.export_all_config(os.path.join(config_dir, 'config.json'))

    config = config_manager.get_config()
    expected_config = {
        'roles': ['admin', 'user'],
        'permissions': {
            'admin': ['read', 'write'],
            'user': ['read']
        },
        'feature_flags': {
            'feature1': True,
            'feature2': False
        },
        'webhooks': {
            'hook1': 'endpoint1',
            'hook2': 'endpoint2'
        },
        'products': {
            'product1': 'description1',
            'product2': 'description2'
        },
        'auth_hooks': {
            'hook1': 'endpoint1'
        }
    }
    assert config == expected_config

def test_config_export_failure_path(tmp_path):
    config_dir = setup_config_file(tmp_path)
    write_config_file('config.json', {})

    with pytest.raises(SystemExit):
        sys_export.export_all_config(os.path.join(config_dir, 'config.json'))

def test_config_export_happy_path(tmp_path):
    config_dir = setup_config_file(tmp_path)
    export_config = sys_export.export_all_config(os.path.join(config_dir, 'config.json'))

    assert export_config == {
        'roles': ['admin', 'user'],
        'permissions': {
            'admin': ['read', 'write'],
            'user': ['read']
        },
        'feature_flags': {
            'feature1': True,
            'feature2': False
        },
        'webhooks': {
            'hook1': 'endpoint1',
            'hook2': 'endpoint2'
        },
        'products': {
            'product1': 'description1',
            'product2': 'description2'
        },
        'auth_hooks': {
            'hook1': 'endpoint1'
        }
    }

def test_config_export_failure_path(tmp_path):
    config_dir = setup_config_file(tmp_path)
    write_config_file('config.json', {})

    with pytest.raises(SystemExit):
        sys_export.export_all_config(os.path.join(config_dir, 'config.json'))
    """
