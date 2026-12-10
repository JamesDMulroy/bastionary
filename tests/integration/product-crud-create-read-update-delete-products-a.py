# -*- coding: utf-8

import os
import pytest
import numpy as np
import torch
from PIL import Image
from torch import Tensor

from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import FastAPI

from fastapi import status

app = FastAPI()

# Define a fake database
db_data = {
    "product1": {"id": 1, "name": "Product 1", "price": 10.99},
    "product2": {"id": 2, "name": "Product 2", "price": 20.99},
}

# Define a fixture to get the current product
@pytest.fixture
async def product():
    return db_data["product1"]

# Define a test to test product CRUD operations
async def test_product_crud():
    # Test create operation
    product_id = 3
    response = await app.put_product(product_id, {"name": "Product 3", "price": 30.99})
    assert response.status_code == 201

    # Test read operation
    response = await app.get_product(product_id)
    assert response.json()["name"] == "Product 3"

    # Test update operation
    updated_product_id = 3
    response = await app.put_product(updated_product_id, {"name": "Updated Product 3", "price": 31.99})
    assert response.status_code == 200

    # Test delete operation
    response = await app.delete_product(updated_product_id)
    assert response.status_code == 204

# Define a test to test product CRUD operations with invalid data
async def test_product_crud_invalid_data():
    # Test create operation with invalid data
    product_id = 3
    response = await app.put_product(product_id, {"name": "Product 3", "price": "Invalid price"})
    assert response.status_code == 422

    # Test read operation with invalid data
    response = await app.get_product(product_id)
    assert response.status_code == 404

    # Test update operation with invalid data
    updated_product_id = 3
    response = await app.put_product(updated_product_id, {"name": "Updated Product 3", "price": "Invalid price"})
    assert response.status_code == 422

    # Test delete operation with invalid data
    response = await app.delete_product(updated_product_id)
    assert response.status_code == 404
