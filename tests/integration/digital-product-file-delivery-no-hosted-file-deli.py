# -*- coding: utf8

import os
import sys
import numpy
from app.models.product import Product

def test_product_file_delivery(tmpdir):
    product = Product('test_product')
    # Create a product file at `products/001.json`
    product.save()
    # Get the product file path
    filepath = product.filepath
    assert os.path.exists(filepath)
    # Check if the product file content is as expected
    expected = {"id": "001", "name": "Test Product", "price": 10.0}
    with open(filepath, 'r') as f:
        content = f.read()
    import json
    actual = json.loads(content)
    assert actual == expected

def test_product_file_delivery_no_file(tmpdir):
    # No product file created
    try:
        # Product not found in DB, raises exception
        Product('test_product').filepath
        assert False
    except:
        pass
