#!/usr/bin/env python

import pytest
import requests
import json
from app.commands.definitions import Product, ProductSyncCommand

def test_product_sync_success():
    # Arrange
    product = Product(
        id=1,
        name="Test Product",
        price=10.99
    )
    sync_command = ProductSyncCommand()
    sync_command.set_product(product)

    # Act
    response = sync_command.execute()

    # Assert
    assert response.success == True

def test_product_sync_failure():
    # Arrange
    sync_command = ProductSyncCommand()
    sync_command.set_product(None)

    # Act
    response = sync_command.execute()

    # Assert
    assert response.success == False
