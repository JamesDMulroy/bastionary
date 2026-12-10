"""
# Mock factory for Bastionary product stats module

from datetime import datetime

def create_product_stats_product_data():
    return {
        'id': 'prod_123',
        'name': 'Test Product',
        'created_at': datetime(2022, 1, 1),
        'updated_at': datetime(2022, 1, 15),
        'category': 'Electronics',
        'price': 99.99
    }

def create_product_stats_product_data_array(num_products):
    return [create_product_stats_product_data() for _ in range(num_products)]

def create_product_stats_product_data_error():
    return {
        'id': 'prod_123',
        'name': 'Test Product',
        'created_at': datetime(2022, 1, 1),
        'updated_at': datetime(2022, 1, 15),
        'category': 'Electronics',
        'price': 99.99,  # missing required field
        'error': 'This product has an error'
    }

def create_product_stats_product_data_array_with_error(num_products):
    return [create_product_stats_product_data_error() for _ in range(num_products)]

def create_product_stats_request_data():
    return {
        'start_date': datetime(2022, 1, 1),
        'end_date': datetime(2022, 1, 31),
        'product_ids': ['prod_123', 'prod_456']
    }

def create_product_stats_request_data_error():
    return {
        'start_date': datetime(2022, 1, 1),
        'end_date': datetime(2022, 1, 31),
        'product_ids': ['prod_123', 'prod_456'],
        'error': 'Invalid product ID'
    }

def create_product_stats_request_data_array(num_requests):
    return [create_product_stats_request_data() for _ in range(num_requests)]

def create_product_stats_request_data_array_with_error(num_requests):
    return [create_product_stats_request_data_error() for _ in range(num_requests)]
"""
