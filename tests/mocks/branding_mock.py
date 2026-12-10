"""
# Factory for Bastionary module `branding`

from __future__ import absolute_import

import logging
import random

def generate_bastion_data():
    return {
        "id": "Bastionary",
        "name": "Bastionary",
        "version": "1.0.0",
        "description": "Bastionary mock factory",
        "author": "Bastionary"
    }

def generate_bastion_brand():
    brands = [
        "Brand 1", "Brand 2", "Brand 3"
    ]
    return random.choice(brands)

def generate_bastion_product():
    products = [
        {
            "name": "Product 1",
            "price": 9.99,
            "rating": 4.5
        },
        {
            "name": "Product 2",
            "price": 19.99,
            "rating": 4.0
        },
        {
            "name": "Product 3",
            "price": 29.99,
            "rating": 4.0
        }
    ]
    return random.choice(products)

def generate_bastion_customer():
    customers = [
        {
            "name": "Customer 1",
            "email": "customer1@example.com",
            "phone": "123-456-7890"
        },
        {
            "name": "Customer 2",
            "email": "customer2@example.com",
            "phone": "987-654-3210"
        },
        {
            "name": "Customer 3",
            "email": "customer3@example.com",
            "phone": "555-555-5555"
        }
    ]
    return random.choice(customers)

def generate_bastion_order():
    orders = [
        {
            "customer": generate_bastion_customer(),
            "product": generate_bastion_product(),
            "date": 1638451200  # 2023-12-01 00:00:00
        }
    ]
    return random.choice(orders)

def generate_bastion_transaction():
    transactions = [
        {
            "order": generate_bastion_order(),
            "amount": 99.99,
            "status": "paid"
        }
    ]
    return random.choice(transactions)
"""
