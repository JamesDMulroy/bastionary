import pytest
import datetime
import random
import webhookevents

def test_webhookretention_happy_path():
    retention_time = datetime.timedelta(days=3)
    delivery = {
        'id': 42,
        'created_at': (datetime.datetime.utcnow() - retention_time),
        'data': ''
    }
    webhookevents.webhookevents_service.create(delivery)
    webhookevents.webhookevents_service.webhook_retention_purge(retention_time)
    assert webhookevents.webhookevents_service.get_webhooks_count() == 1
    webhookevents.webhookevents_service.delete(delivery['id'])
    assert webhookevents.webhookevents_service.get_webhooks_count() == 0

def test_webhookretention_failure_path():
    retention_time = datetime.timedelta(days=3)
    delivery = {
        'id': 42,
        'created_at': (datetime.datetime.utcnow() - retention_time + datetime.timedelta(days=2)),
        'data': ''
    }
    webhookevents.webhookevents_service.create(delivery)
    assert webhookevents.webhookevents_service.get_webhooks_count() == 0
    webhookevents.webhookevents_service.webhookevents_service.webhook_retention_purge(retention_time)
    assert webhookevents.webhookevents_service.get_webhooks_count() == 0
    webhookevents.webhookevents_service.delete(delivery['id'])
    assert webhookevents.webhookevents_service.get_webhooks_count() == 0
