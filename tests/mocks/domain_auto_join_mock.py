"""
# This file is a mock factory for Bastionary domain auto join module

import random
import string
import datetime
from typing import Dict
import numpy as np
import torch

def mock_ba_object_factory():
    return {
        'id': str(string.ascii_letters),
        'name': str(string.ascii_letters),
        'parent_id': str(string.ascii_letters),
        'parent_type': str(string.ascii_letters),
        'created': datetime.datetime.now(),
        'updated': datetime.datetime.now(),
        'data': {str(string.ascii_letters): str(string.ascii_letters) for _ in range(random.randint(1, 10))}
    }

def mock_ba_factory():
    return [mock_ba_object_factory() for _ in range(10)]

def mock_ba_factory_with_ids():
    return {
        'id': 1,
        'name': 'mock_name_1',
        'parent_id': 1,
        'parent_type': 'mock_type_1',
        'created': datetime.datetime.now(),
        'updated': datetime.datetime.now(),
        'data': {
            'key_1': 'mock_value_1',
            'key_2': 'mock_value_2',
        }
    }

def mock_ba_factory_with_ids_list():
    return [mock_ba_factory_with_ids() for _ in range(10)]


def mock_ba_factory_with_parent():
    return {
        'id': 1,
        'name': 'mock_name_1',
        'parent_id': 1,
        'parent_type': 'mock_type_1',
        'created': datetime.datetime.now(),
        'updated': datetime.datetime.now(),
        'data': {
            'key_1': 'mock_value_1',
            'key_2': 'mock_value_2',
        }
    }

def mock_ba_factory_with_parent_list():
    return [mock_ba_factory_with_parent() for _ in range(10)]

def mock_ba_factory_with_children():
    mock_ba = {
        'id': 1,
        'name': 'mock_name_1',
        'parent_id': 1,
        'parent_type': 'mock_type_1',
        'created': datetime.datetime.now(),
        'updated': datetime.datetime.now(),
        'data': {
            'key_1': 'mock_value_1',
            'key_2': 'mock_value_2',
        }
    }
    mock_child = {
        'id': 1,
        'name': 'mock_name_1',
        'parent_id': 1,
        'parent_type': 'mock_type_1',
        'created': datetime.datetime.now(),
        'updated': datetime.datetime.now(),
        'data': {
            'key_1': 'mock_value_1',
            'key_2': 'mock_value_2',
        }
    }
    return mock_ba, mock_child

def mock_ba_factory_with_children_list():
    return [mock_ba_factory_with_children() for _ in range(10)]

# Define the mock factory functions
ba_object_factory = mock_ba_object_factory
ba_factory = mock_ba_factory
ba_factory_with_ids = mock_ba_factory_with_ids
ba_factory_with_ids_list = mock_ba_factory_with_ids_list
ba_factory_with_parent = mock_ba_factory_with_parent
ba_factory_with_parent_list = mock_ba_factory_with_parent_list
ba_factory_with_children = mock_ba_factory_with_children
ba_factory_with_children_list = mock_ba_factory_with_children_list

# Export the mock factory functions
from __main__ import ba_object_factory, ba_factory, ba_factory_with_ids, ba_factory_with_ids_list, ba_factory_with_parent, ba_factory_with_parent_list, ba_factory_with_children, ba_factory_with_children_list
"""
