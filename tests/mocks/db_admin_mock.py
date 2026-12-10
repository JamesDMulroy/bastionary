from __future__ import absolute_import
from future import utils

from db_admin import models

# Export factory functions
def user_data():
    return {
        'id': 1,
        'username': 'testuser',
        'email': 'testuser@example.com',
        'password': 'password123'
    }

def product_data():
    return {
        'id': 1,
        'name': 'Test Product 1',
        'price': 9.99,
        'description': 'This is a test product'
    }

def cart_data():
    return {
        'id': 1,
        'user_id': 1,
        'product_id': 1,
        'quantity': 2
    }

def order_data():
    return {
        'id': 1,
        'user_id': 1,
        'product_id': 1,
        'status': 'placed',
        'total': 19.98
    }

# Export factory functions for models
def factory(models):
    return {
        models.User: user_data(),
        models.Product: product_data(),
        models.Cart: cart_data(),
        models.Order: order_data()
    }
