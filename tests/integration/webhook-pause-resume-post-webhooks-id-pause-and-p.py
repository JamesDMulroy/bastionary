import pytest
from app import services
from app import models
from .webhook_service import WebhookService

def test_webhook_pause():
    # Given
    webhook = models.Webhook.create(
        name='test-webhook',
        description='Test webhook',
        url='https://example.com/webhook',
        status=models.WebhookStatus.ACTIVE,
        endpoint_id=123,
        endpoint_type=models.WebhookType.WEBHOOK_TYPE_HTTP
    )
    service = WebhookService(webhook)

    # When
    result = service.pause()

    # Then
    assert result == models.Webhook.pause_status

def test_webhook_pause_non_existent_id_fails():
    # Given
    service = WebhookService(webhook_id=123456789)
    service.pause()

    # Then
    assert service.pause().status == models.WebhookStatus.ACTIVE

    # Given
    service = WebhookService(webhook_id=987654321)
    service.pause()

    # Then
    assert service.pause().status == models.WebhookStatus.ACTIVE

    # Given
    service = WebhookService(webhook_id=-100000)
    service.pause()

    # Then
    assert service.pause().status == models.WebhookStatus.ACTIVE
