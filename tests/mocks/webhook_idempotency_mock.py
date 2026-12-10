"""
# This module exports a factory function for producing realistic test fixtures for a webhooks service.
"""

import random
import string
import typing

from dataclasses import dataclass
from typing import List, Dict, Any
from webhooks import Webhook

@dataclass
class WebhookFactory:
    def __init__(self):
        self.webhook_names = list(string.ascii_letters)[0:10]
        self.webhook_data_types = ['json', 'form']
        self.webhook_statuses = ['created', 'sent', 'failed', 'successful']
        self.webhook_urls = ['https://example.com/webhook1', 'https://example.com/webhook2']

    def create_webhook(
        self, name: str = None, data_type: str = None, status: str = None, url: str = None
    ) -> Webhook:
        if name is None:
            name = random.choice(self.webhook_names)
        if data_type is None:
            data_type = random.choice(self.webhook_data_types)
        if status is None:
            status = random.choice(self.webhook_statuses)
        if url is None:
            url = random.choice(self.webhook_urls)
        return Webhook(name, data_type, status, url)

    def create_webhook_list(self, count: int = 10) -> List[Webhook]:
        return [self.create_webhook() for _ in range(count)]

    def create_webhook_dict(self, count: int = 10) -> Dict[str, Webhook]:
        return {f'webhook{i}': self.create_webhook() for i in range(count)}
"""
from webhooks import Webhook

factory = WebhookFactory()

# create 5 webhooks
webhooks = factory.create_webhook_list(count=5)

# create a dictionary of 10 webhooks
webhook_dict = factory.create_webhook_dict(count=10)

# create a single webhook
webhook = factory.create_webhook(name='webhook_name', data_type='json', status='sent', url='https://example.com/webhook1')
"""
