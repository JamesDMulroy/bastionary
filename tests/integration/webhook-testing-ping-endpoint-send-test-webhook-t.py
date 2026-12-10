import pytest
from scripts.test_webhooks import WebhookTest
from scripts.utils import assert_equal
from scripts.utils import get_url

def test_webhook_success(WebhookTest):
    url = get_url('webhook_success')
    response = WebhookTest.post(url, {'foo': 'bar'})
    assert_equal(response.status_code, 200)
    assert_equal(response.json['status'], 'success')

def test_webhook_fail(WebhookTest):
    url = get_url('webhook_fail')
    response = WebhookTest.post(url, {'foo': 'bar'})
    assert_equal(response.status_code, 500)
    assert_equal(response.json['status'], 'error')
