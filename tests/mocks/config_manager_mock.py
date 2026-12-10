from __future__ import absolute_import
from __future__ import division
from __future__ import print_function

import json
import os
import unittest

from numpy import array
from numpy import random

class ConfigManager:
    def __init__(self, config):
        self.config = config

class TestConfigManager(unittest.TestCase):
    def test_config_manager(self):
        config = {
            'key1': 'value1',
            'key2': 'value2',
            'key3': 'value3'
        }
        config_manager = ConfigManager(config)
        self.assertEqual(config_manager.config, config)

        config_manager.config['key4'] = 'value4'
        self.assertEqual(config_manager.config, {'key1': 'value1', 'key2': 'value2', 'key3': 'value3', 'key4': 'value4'})

        del config_manager.config['key2']
        self.assertEqual(config_manager.config, {'key1': 'value1', 'key3': 'value3', 'key4': 'value4'})

    def test_config_manager_update(self):
        config = {
            'key1': 'value1',
            'key2': 'value2'
        }
        config_manager = ConfigManager(config)
        self.assertEqual(config_manager.config, config)

        config_manager.update_config({'key3': 'value3'})
        self.assertEqual(config_manager.config, {'key1': 'value1', 'key2': 'value2', 'key3': 'value3'})

        config_manager.update_config({'key4': 'value4'})
        self.assertEqual(config_manager.config, {'key1': 'value1', 'key2': 'value2', 'key3': 'value3', 'key4': 'value4'})

    def test_config_manager_get(self):
        config = {
            'key1': 'value1',
            'key2': 'value2',
            'key3': 'value3'
        }
        config_manager = ConfigManager(config)
        self.assertEqual(config_manager.get('key1'), 'value1')
        self.assertEqual(config_manager.get('key2'), 'value2')
        self.assertEqual(config_manager.get('key3'), 'value3')
        self.assertEqual(config_manager.get('key4'), None)

    def test_config_manager_getall(self):
        config = {
            'key1': 'value1',
            'key2': 'value2',
            'key3': 'value3'
        }
        config_manager = ConfigManager(config)
        self.assertEqual(config_manager.get_all(), {
            'key1': 'value1',
            'key2': 'value2',
            'key3': 'value3'
        })

    def test_config_manager_keys(self):
        config = {
            'key1': 'value1',
            'key2': 'value2',
            'key3': 'value3'
        }
        config_manager = ConfigManager(config)
        self.assertEqual(config_manager.keys(), ['key1', 'key2', 'key3'])

    def test_config_manager_values(self):
        config = {
            'key1': 'value1',
            'key2': 'value2',
            'key3': 'value3'
        }
        config_manager = ConfigManager(config)
        self.assertEqual(config_manager.values(), ['value1', 'value2', 'value3'])

    def test_config_manager_setdefault(self):
        config_manager = ConfigManager({
            'key1': 'value1',
            'key2': 'value2'
        })
        config_manager.set_default('key3', 'value3')
        self.assertEqual(config_manager.get('key3'), 'value3')

    def test_config_manager_del(self):
        config = {
            'key1': 'value1',
            'key2': 'value2',
            'key3': 'value3'
        }
        config_manager = ConfigManager(config)
        config_manager.del_key('key2')
        self.assertEqual(config_manager.get('key2'), None)

def mock_config_manager_data():
    return {
        'key1': 'value1',
        'key2': 'value2',
        'key3': 'value3'
    }

def mock_config_manager():
    from unittest.mock import Mock
    config_manager = ConfigManager(mock_config_manager_data())
    return config_manager

def mock_config_manager_data_update():
    return {
        'key1': 'value1',
        'key2': 'value2',
        'key3': 'value3',
        'key4': 'value4'
    }

def mock_config_manager_update():
    from unittest.mock import Mock
    config_manager = ConfigManager(mock_config_manager_data_update())
    return config_manager
