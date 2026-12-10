import pytest
import json
import logging

from app.services import webhooks_outbound
from app.routers.webhooks_outbound import WebhooksOutboundApp

def test_webhooks_outbound_happy():
    with webhooks_outbound.app().test_request_context('/events') as req:
        req.json = {'name': 'test_event'}
        req.headers['Authorization'] = 'test_token'
        res = webhooks_outbound.hub_events(req)
        assert res.status_code == 201
        assert res.json['id'] == 'test_event'

def test_webhooks_outbound_failing_subscription():
    with webhooks_outbound.app().test_request_context('/events') as req:
        req.json = {'name': 'test_event'}
        req.headers['Authorization'] = 'test_token'
        res = webhooks_outbound.hub_events(req)
        assert res.status_code == 400
        assert res.json == {'error': 'Subscription not found'}
