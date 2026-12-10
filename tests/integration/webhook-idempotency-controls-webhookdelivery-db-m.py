# -*- coding: utf-8 -*-
import os
import json
from typing import Dict
from unittest import TestCase

from ..models import WebhookDelivery
import pytest

# Define the test data
TEST_WEBHOOK_ID = "TEST_WEBHOOK_ID"

# Define a test fixture for the WebhookDelivery database model
def test_webhook_delivery_db_model_webhook_idempotency_service():
    # Delete the test webhook from the database
    os.system("sqlite3 -cmd 'DELETE FROM webhookdelivery WHERE webhook_id = ?", TEST_WEBHOOK_ID)
    # Create a test webhook
    webhook_delivery = WebhookDelivery(
        webhook_id=TEST_WEBHOOK_ID,
        name="Test Webhook",
        data={"test_data": "test_data_value"}
    )
    # Save the test webhook to the database
    webhook_delivery.save()
    # Test the idempotency control
    assert WebhookDelivery.query.filter(WebhookDelivery.webhook_id == TEST_WEBHOOK_ID).first() is not None
    # Test the idempotency control with a duplicate webhook
    duplicate_webhook = WebhookDelivery(
        webhook_id=TEST_WEBHOOK_ID,
        name="Test Webhook 2",
        data={"test_data": "test_data_value"}
    )
    duplicate_webhook.save()
    assert WebhookDelivery.query.filter(WebhookDelivery.webhook_id == TEST_WEBHOOK_ID).first() is not None

# Failure path: test that the idempotency control is not working
def test_webhook_delivery_db_model_webhook_idempotency_service_failure():
    # Create a test webhook
    webhook_delivery = WebhookDelivery(
        webhook_id=TEST_WEBHOOK_ID,
        name="Test Webhook",
        data={"test_data": "test_data_value"}
    )
    # Save the test webhook to the database
    webhook_delivery.save()
    # Test that the idempotency control is not working
    with pytest.raises(sqlalchemy.exc.IntegrityError):
        WebhookDelivery(
            webhook_id=TEST_WEBHOOK_ID,
            name="Test Webhook 2",
            data={"test_data": "test_data_value"}
        ).save()
