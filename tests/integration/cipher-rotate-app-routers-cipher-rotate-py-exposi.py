#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import pytest
import requests
from unittest.mock import patch
from app import create_app
from tests import api

def test_cipher_rotate_status_success():
    app = create_app()
    with patch('app.routers.cipher_rotate.CipherRotateController.get_status'):
        response = requests.get('http://localhost:5000/api/cipher-rotate/status')
        assert response.status_code == 200
        assert response.json == {
            'status': 'ok'
        }

def test_cipher_rotate_status_failure():
    app = create_app()
    with patch('app.routers.cipher_rotate.CipherRotateController.get_status'):
        response = requests.get('http://localhost:5000/api/cipher-rotate/status')
        assert response.status_code == 500
        assert response.json == {
            'error': 'Internal Server Error'
        }
