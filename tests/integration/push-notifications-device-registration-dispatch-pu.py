import pytest

import app.commands_definitions

def test_push_notifications():
    # setup
    import logging
    import unittest
    import os
    import json

    # setup
    class DummySession:
        def __init__(self):
            self.config = {}
            self.user_metadata_json = {
                'fcm_server_key': '123456'
            }

        def get_user_metadata_json(self):
            return self.user_metadata_json

    # given
    session = DummySession()

    # when
    result = app.commands_definitions.push_register(
        session,
        {
            'device_id': '12345'
        }
    )

    # then
    assert result == 0

    # when
    result = app.commands_definitions.push_notify(
        session,
        {
            'device_id': '12345',
            'message': 'Hello, world!'
        }
    )

    # then
    assert result == 0

    # when
    result = app.commands_definitions.push_unregister(
        session,
        {
            'device_id': '12345'
        }
    )

    # then
    assert result == 0

    # given
    class DummyFCM:
        def __init__(self, key):
            self.key = key

        def dispatch(self, message):
            return {'message': message}

    # given
    class DummyConfig:
        def __init__(self, fcm_server_key):
            self.fcm_server_key = fcm_server_key

        @property
        def fcm(self):
            if self.fcm_server_key:
                return DummyFCM(self.fcm_server_key)
            else:
                return None

    # given
    session = DummySession()
    session.config = DummyConfig('123456')

    # when
    result = app.commands_definitions.push_notify(
        session,
        {
            'device_id': '12345',
            'message': 'Hello, world!'
        }
    )

    # then
    assert result == {'message': 'Hello, world!'}
