import pytest
import uuid
from app.services.webhook_retention import WebhookRetentionService
from app.services.webhook_retention import get_webhook_retention_service
from tests.utils.db import create_test_db
from tests.utils.utils import create_webhook

def test_webhook_delivery_success(webhook_retention_service):
    webhook = create_webhook('key')
    message = 'message'
    delivery_result = webhook_retention_service.deliver_webhook(webhook, message)
    assert delivery_result == {'status': 'success'}

def test_webhook_delivery_error(webhook_retention_service):
    webhook = create_webhook('key')
    delivery_result = webhook_retention_service.deliver_webhook(webhook, 'error_message')
    assert delivery_result == {'status': 'failed'}
