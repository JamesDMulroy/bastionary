import json
import random
import os
import tempfile
import webhooks
import numpy as np

from flask import Flask, request, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from mock_webhook import MockWebhook

def get_test_db_file(tmp_dir, prefix):
    return os.path.join(tmp_dir, f'{prefix}_webhook.db')

def generate_webhook_config(tmp_dir):
    tmp_db_file = get_test_db_file(tmp_dir, 'test')
    config = {
        'database': tmp_db_file,
        'secret_key': 'test-only'
    }
    return config

def generate_random_string(length):
    return ''.join(random.choice('0123456789abcdef') for _ in range(length))

def generate_random_string_dict(length, size):
    return {generate_random_string(length): generate_random_string(length) for _ in range(size)}

class FakeWebhook:
    def __init__(self, config):
        self.config = config

    def get(self):
        return {
            'id': generate_random_string(12),
            'type': generate_random_string(20),
            'data': generate_random_string(32),
            'timestamp': int(random.random() * 1000000)
        }

class FakeModel:
    def __init__(self, config):
        self.config = config

    def get(self):
        return {
            'id': generate_random_string(12),
            'name': generate_random_string(20),
            'data': generate_random_string(32)
        }

class FakeForm(FlaskForm):
    def __init__(self, config):
        self.config = config
        self.model = FakeModel(config)
        self.webhook = FakeWebhook(config)

    def populate(self):
        return {
            'form_data': generate_random_string_dict(10, 5)
        }

    def validate(self):
        return {
            'valid': True
        }

    def save(self):
        return {
            'saved': True
        }

def generate_webhook_config(tmp_dir):
    return generate_webhook_config(tmp_dir)

def mock_webhook_factory(tmp_dir):
    tmp_webhook_config = generate_webhook_config(tmp_dir)
    db_file = get_test_db_file(tmp_dir, 'webhook')
    with open(db_file, 'w') as f:
        f.write('')

    return {
        'db_file': db_file,
        'webhook': FakeWebhook(tmp_webhook_config),
        'config': tmp_webhook_config
    }
