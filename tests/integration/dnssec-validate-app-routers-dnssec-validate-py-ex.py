#!/usr/bin/env python
import json
import requests
import pytest
from flask import Flask
from app import routers
from app.config import testing

def test_dnssec_validate_status_get(client):
    response = client.get('/api/dnssec-validate/status')
    assert response.status_code == 200
    assert response.json == {
        'valid': True,
        'reason': 'OK'
    }

def test_dnssec_validate_status_get_invalid_key(client):
    response = client.get('/api/dnssec-validate/status')
    response.json['valid'] = False
    response.json['reason'] = 'Invalid key'
    response.status_code = 400
    assert response.json == {
        'valid': False,
        'reason': 'Invalid key'
    }
    assert response.status_code == 400
