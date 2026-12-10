# tests/test_integration/alembic/test_delivery_dead_letter.py

import os
import pytest

from app.alembic import Delivery, Message, DeliveryStatusEnum

from tests.utils import create_test_delivery, create_test_alembic

@pytest.mark.integration
def test_dead_letter_listing_success(
    test_alembic: str,
    delivery: Delivery,
    endpoint: str = '/path/to/endpoint'
):
    # Create test data
    message = create_test_message()
    create_test_delivery(delivery, message)

    # Run the command
    create_test_alembic(test_alembic)
    create_test_message(message)

    # Assert that the message is correctly delivered to the dead letter queue
    dead_letter_list = delivery.dead_letter_list(endpoint)
    assert len(dead_letter_list) == 1

def test_dead_letter_listing_failure_endpoint_not_existent():
    # Test that the endpoint does not exist in the dead letter queue
    delivery = create_test_delivery()
    assert delivery.dead_letter_list('non_existent_endpoint') == []
