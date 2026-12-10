"""
import random

def get_random_string(length):
    return ''.join(random.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(length))

def get_random_int(max_value=None):
    if max_value is None:
        return random.randint(0, 100)
    else:
        return random.randint(0, max_value)

def get_random_bool():
    return random.choice([True, False])

def get_random_list(length=5):
    return [get_random_string(4) for _ in range(length)]

def get_random_dict():
    return {get_random_string(4): get_random_int(10) for _ in range(5)}

def get_random_object():
    return {
        'key': get_random_string(4),
        'subkey': get_random_string(4),
        'value': get_random_int(10)
    }
"""
def get_mock_schema():
    return {
        'types': ['String', 'Int', 'Float', 'Boolean'],
        'types_map': {
            'String': {'kind': 'String'},
            'Int': {'kind': 'Int'},
            'Float': {'kind': 'Float'},
            'Boolean': {'kind': 'Boolean'}
        }
    }

def get_mock_type():
    return 'Int'

def get_mock_field():
    return {
        'type': get_mock_type(),
        'description': 'mock_field_description',
        'args': {},
        'args_map': {}
    }
