import pytest

def test_webhook_service_happy_path():
    from app.services.webhook_service import WebhookService
    service = WebhookService('http://localhost:5000')
    assert service.get_url() == 'http://localhost:5000/webhook'

def test_webhook_service_no_secret():
    from app.services.webhook_service import WebhookService
    with pytest.raises(Exception):
        service = WebhookService('http://localhost:5000', 'secret')
        service.get_url()
