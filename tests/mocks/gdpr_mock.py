# -*- coding: utf-8 -*-

from __future__ import absolute_import, division, print_function

import numpy as np

def mock_factory():
    """Returns a dictionary with mock data for the gdpr module's test cases."""
    return {
        'user1': {
            'id': 'user1',
            'name': 'John Doe',
            'age': 30
        },
        'user2': {
            'id': 'user2',
            'name': 'Jane Doe',
            'age': 25
        },
        'product1': {
            'id': 'product1',
            'name': 'Product A',
            'price': 19.99
        },
        'product2': {
            'id': 'product2',
            'name': 'Product B',
            'price': 9.99
        },
        'order1': {
            'id': 'order1',
            'user_id': 'user1',
            'product_id': 'product1',
            'created_at': 1643723400,
            'completed': True
        },
        'order2': {
            'id': 'order2',
            'user_id': 'user2',
            'product_id': 'product1',
            'created_at': 1643723500,
            'completed': True
        }
    }
