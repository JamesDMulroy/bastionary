# test_store.py
import pytest
from app.commands import definitions

def test_store_happy_path():
    store = definitions.ProductStore()

    # Create a product
    product = definitions.Product(
        id='product-1',
        name='Test Product',
        description='This is a test product',
        price=10.99
    )

    # Add product to store
    store.add_product(product)

    # Filter by name
    filtered_products = store.filter_by_name('Test Product')
    assert len(filtered_products) == 1
    assert filtered_products[0].name == 'Test Product'

    # Filter by price
    filtered_products = store.filter_by_price(10.99)
    assert len(filtered_products) == 1
    assert filtered_products[0].price == 10.99

def test_store_no_products():
    store = definitions.ProductStore()

    # Filter by name that doesn't exist
    filtered_products = store.filter_by_name('Non-existent Product')
    assert len(filtered_products) == 0
