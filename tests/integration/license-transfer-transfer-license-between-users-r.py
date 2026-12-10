# test_compliance.py

from __future__ import division
import pytest
import numpy as np
import os
import subprocess
from app import services, api

def test_license_transfer_happy_path():
    # Set up a happy-path test environment.
    # Create a new user
    user1 = services.create_user('Alice')
    user2 = services.create_user('Bob')
    # Create a new product with Alice as owner and Bob as contributor
    product = services.create_product('Product', user1, user2)
    # Transfer the license from Alice to Bob
    result = api.transfer_license(user2, product, 'LICENSE.TRANSFER', 1)
    # Check that the transfer was successful
    assert result == 'success'
    # Check that the product owner is now Bob
    assert services.get_product_owner(product) == user2
    # Check that the product contributor list includes Alice
    assert services.get_product_contributors(product) == [user1]
    # Check that the product license count is 1
    assert services.get_product_license_count(product) == 1

def test_license_transfer_invalid_product():
    # Set up a failure-path test environment.
    # Create a new user
    user1 = services.create_user('Alice')
    # Try to transfer a non-existent product license
    result = api.transfer_license(user1, 'NonExistentProduct', 'LICENSE.TRANSFER', 1)
    # Check that the result is an error
    assert result == 'error'
