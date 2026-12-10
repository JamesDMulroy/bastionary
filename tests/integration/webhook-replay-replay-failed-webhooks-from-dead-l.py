import pytest

from webhook_replay import WebhookReplayService, WebhookReplayRouter

def test_webhook_replay_happy_path():
    service = WebhookReplayService()
    router = WebhookReplayRouter(service)
    assert router.replay_webhook('test-webhook', {'foo': 'bar'}) == {'foo': 'bar'}

def test_webhook_replay_failure_path():
    service = WebhookReplayService()
    router = WebhookReplayRouter()
    assert router.replay_webhook('non-existent-webhook') is None
