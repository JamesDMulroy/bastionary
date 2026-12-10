"""
import pytest
import os
import json
import time
import datetime
from typing import Dict, List

from bastion.webhooks.db import WebhooksDB
from bastion.webhooks.webhook import Webhook
from bastion.webhooks.outbound import OutboundWebhook
from bastion.webhooks.outbound import OutboundWebhookService

class TestOutboundWebhook:
    def setup_method(self):
        self.webhook = Webhook(
            name='test_webhook',
            url='https://example.com/webhook/endpoint',
            secret='super_secret_key'
        )
        self.outbound_service = OutboundWebhookService()

    def test_outbound_webhook_service(self):
        self.outbound_service.add_webhook(self.webhook)

        webhook = self.outbound_service.get_webhook_by_name(self.webhook.name)
        assert webhook

        assert self.outbound_service.get_webhooks_count() == 1
        assert self.outbound_service.is_webhook_active(webhook)

        with self.assertRaises(ValueError) as e:
            self.outbound_service.remove_nonexistant_webhook('nonexistant_webhook')
            assert 'Webhook not found' == str(e)

        self.outbound_service.remove_webhook(webhook)
        assert self.outbound_service.get_webhooks_count() == 0

    def test_outbound_webhook_service_failure(self):
        self.outbound_service.add_webhook(self.webhook)

        with self.assertRaises(TypeError) as e:
            self.outbound_service.remove_webhook(None)

        with self.assertRaises(ValueError) as e:
            self.outbound_service.remove_webhook('nonexistant_webhook')
            assert 'Webhook not found' == str(e)

        with self.assertRaises(TypeError) as e:
            self.outbound_service.add_webhook(None)

        with self.assertRaises(TypeError) as e:
            self.outbound_service.get_webhook_by_name(None)

class WebhookDatastore:
    def add_webhook(self, webhook):
        pass

    def remove_webhook(self, webhook):
        pass

    def get_webhooks_count(self):
        return 0

    def is_webhook_active(self, webhook):
        return True

    def get_webhook_by_name(self, name):
        return None

    def remove_nonexistant_webhook(self, name):
        return None
"""
