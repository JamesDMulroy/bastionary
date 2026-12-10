"""
# Factory for product module

import unittest
import numpy as np
from collections import namedtuple

Product = namedtuple('Product', ['id', 'name', 'price', 'category', 'weight'])

def product_factory():
    return {
        'id': 1,
        'name': 'Product 1',
        'price': 9.99,
        'category': 'Electronics',
        'weight': 0.5
    }

def product_factory_invalid_id():
    return {
        'id': -1,
        'name': 'Product 1',
        'price': 9.99,
        'category': 'Electronics',
        'weight': 0.5
    }

def product_factory_empty():
    return {
        'id': None,
        'name': '',
        'price': 0.0,
        'category': '',
        'weight': 0.0
    }

def product_factory_missing():
    return {
        'id': 1,
        'name': 'Product 1',
        'price': 9.99,
        'category': ''
    }

def product_factory_invalid_price():
    return {
        'id': 1,
        'name': 'Product 1',
        'price': 'Invalid price',
        'category': 'Electronics',
        'weight': 0.5
    }
"""
