"""
# Factory for generating test fixtures for the Bastionary module

import numpy as np
from typing import NamedTuple

def generate_random_string():
    return np.random.choice(['a', 'b', 'c', 'd', 'e']).tostring(10)

def generate_random_float():
    return np.random.rand()

def generate_random_list():
    return np.random.randint(0, 100, 10)

def generate_random_dict():
    return {generate_random_string(): generate_random_string() for _ in range(10)}

def generate_random_tuple():
    return tuple(generate_random_list())

def generate_random_named_tuple():
    return NamedTuple('TestTuple', [('a', int), ('b', float)])(generate_random_int(), generate_random_float())

def generate_random_bas(
    name: str = 'default_name',
    value: float = 0.5,
    unit: str = 'unit'
):
    return {'name': name, 'value': value, 'unit': unit}

def generate_random_fixture():
    return {
        'name': generate_random_string(),
        'type': generate_random_string(),
        'description': generate_random_string(),
        'bas': generate_random_bas(),
        'options': [generate_random_bas() for _ in range(5)]
    }

def generate_random_options():
    return [generate_random_bas() for _ in range(5)]

def generate_random_data():
    return {
        'fixture': generate_random_fixture(),
        'options': generate_random_options(),
        'extra': generate_random_list()
    }

def generate_random_data_list():
    return [generate_random_data() for _ in range(3)]

def generate_random_data_named_tuple():
    return NamedTuple('TestTuple', [('name', str), ('data', list)])(generate_random_data_list())

def generate_random_data_list_of_tuples():
    return [generate_random_tuple() for _ in range(10)]

def generate_random_fixture_named_tuple():
    return NamedTuple('TestTuple', [('name', str), ('type', str), ('description', str), ('bas', tuple), ('options', list)])(generate_random_fixture())
"""
