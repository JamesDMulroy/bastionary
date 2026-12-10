#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
from app.commands.definitions import (
    Event,
    event_types,
    UserCreatedEvent,
    UserUpdatedEvent,
    LicenseActivatedEvent,
    LicenseDeactivatedEvent,
    TeamCreatedEvent,
    MemberAddedEvent,
    AppInstalledEvent,
    KeyRotatedEvent,
    SystemAlertEvent,
    WebhooksConfig,
)

class TestWebhooks:
    def test_happy_path(self):
        # Create a test WebhooksConfig object
        config = {
            'user_created': {
                'enabled': True,
                'event_type': event_types.UserCreatedEvent,
                'url': 'https://example.com/user_created'
            },
            'user_updated': {
                'enabled': False,
                'event_type': event_types.UserUpdatedEvent,
                'url': 'https://example.com/user_updated'
            },
            # ... other events ...
        }

        # Create a test event
        event = Event(
            event_type=UserCreatedEvent,
            event_data={}
        )

        # Test that the correct webhook is sent on the correct event type
        webhooks_config = WebhooksConfig(config)
        webhooks_config.send(event)
        assert webhooks_config._sent_webhooks == [config['user_created']['url']]

    def test_failure_path(self):
        # Create a test WebhooksConfig object with an invalid event type
        config = {
            'user_created': {
                'enabled': True,
                'event_type': event_types.UserCreatedEvent,
                'url': 'https://example.com/user_created'
            },
            'other_event': {
                'enabled': True,
                'event_type': 'InvalidEvent',
                'url': 'https://example.com/other_event'
            }
        }

        # Create a test event of an invalid type
        event = Event(
            event_type=Event,
            event_data={}
        )

        # Test that the invalid event type is not sent
        webhooks_config = WebhooksConfig(config)
        webhooks_config.send(event)
        assert webhooks_config._sent_webhooks == []
