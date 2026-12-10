# -*- coding: utf-8 -*-

from __future__ import absolute_import

import pytest
import os
import sys
from pathlib import Path
from unittest import mock

import bastion.sms_auth as sms_auth

class TestSmsAuth:
    def test_happy_path(self):
        # Happy path test
        def happy_path():
            with mock.patch('bastion.sms_auth.SmsAuth.get_config'):
                config = {
                    'sms_account_id': 'your_account_id',
                    'auth_key': 'your_auth_key',
                    'auth_secret': 'your_auth_secret'
                }
                with mock.patch('bastion.sms_auth.SmsAuth.send_message') as mock_send_message:
                    mock_send_message.return_value = None
                    auth = sms_auth.SmsAuth(config['sms_account_id'], config['auth_key'], config['auth_secret'])
                    # Check message sending
                    assert auth.send_message(config['your_message']) is None
                    # Check authentication sending
                    assert auth.authenticate() is None
                    # Check configuration loading
                    assert auth.get_config() == config

        happy_path()

    def test_invalid_config(self):
        # Invalid configuration test
        def invalid_config():
            with mock.patch('bastion.sms_auth.SmsAuth.get_config'):
                config = {
                    'sms_account_id': None
                }
                with mock.patch('bastion.sms_auth.SmsAuth.send_message') as mock_send_message:
                    mock_send_message.return_value = None
                    with pytest.raises(KeyError):
                        sms_auth.SmsAuth(config['sms_account_id'], config['auth_key'], config['auth_secret'])

        # Test with empty config
        def empty_config():
            with mock.patch('bastion.sms_auth.SmsAuth.get_config'):
                config = {}
                with pytest.raises(KeyError):
                    sms_auth.SmsAuth('your_config_key', 'your_auth_key', 'your_auth_secret')

        # Test with missing config key
        def missing_config_key():
            with mock.patch('bastion.sms_auth.SmsAuth.get_config'):
                config = {
                    'sms_account_id': 'your_account_id',
                    'auth_key': 'your_auth_key'
                }
                with pytest.raises(KeyError):
                    sms_auth.SmsAuth(config['sms_account_id'], config['auth_key'], config['auth_secret'])

        invalid_config()
        empty_config()
        missing_config_key()

    def test_config_file_path(self):
        # Test with invalid config file path
        def invalid_config_file_path():
            with mock.patch('bastion.sms_auth.SmsAuth.get_config'):
                os.environ['config_file'] = 'your_config_path'
                with pytest.raises(FileNotFoundError):
                    sms_auth.SmsAuth.get_config()

        # Test with non-existent config file
        def non_existent_config_file():
            with mock.patch('bastion.sms_auth.SmsAuth.get_config'):
                os.environ['config_file'] = '/path/to/your/config/file'
                with pytest.raises(FileNotFoundError):
                    sms_auth.SmsAuth.get_config()

        # Test with config file with invalid format
        def invalid_config_file_format():
            with mock.patch('bastion.sms_auth.SmsAuth.get_config'):
                os.environ['config_file'] = '/path/to/your/config/file'
                with pytest.raises(configparser.ConfigParseError):
                    sms_auth.SmsAuth.get_config()

        invalid_config_file_path()
        non_existent_config_file()
        invalid_config_file_format()
