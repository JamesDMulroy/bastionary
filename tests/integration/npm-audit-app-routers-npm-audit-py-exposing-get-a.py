#!/usr/bin/env python
import json
from httpretty import HTTPretty
from mock import patch
from flask import Flask
import pytest
from tests import test_data

app = Flask(__name__)

@pytest.fixture
def app_instance():
    return app

@pytest.fixture
def mock_bastion_client(app):
    with patch.multiple('bastion_client') as mock_bastion_client:
        mock_bastion_client.__init__.return_value = lambda *args, **kwargs: None
        return mock_bastion_client

def test_happy_path(mock_bastion_client, app_instance):
    with mock_bastion_client as mock_bastion_client:
        mock_bastion_client.__init__.return_value = lambda *args, **kwargs: {
            'status': 'success',
            'message': 'audit passed'
        }
        with app_instance.test_request_context(
            '/api/npm-audit/status'
        ):
            response = app_instance.test_client().get('/api/npm-audit/status')
            assert response.status_code == 200
            assert response.json == {
                'status': 'success',
                'message': 'audit passed'
            }

def test_failure_path(mock_bastion_client, app_instance):
    with mock_bastion_client as mock_bastion_client:
        mock_bastion_client.__init__.return_value = lambda *args, **kwargs: {
            'status': 'failed',
            'message': 'audit failed'
        }
        with app_instance.test_request_context(
            '/api/npm-audit/status'
        ):
            response = app_instance.test_client().get('/api/npm-audit/status')
            assert response.status_code == 400
            assert response.json == {
                'status': 'failed',
                'message': 'audit failed'
            }
