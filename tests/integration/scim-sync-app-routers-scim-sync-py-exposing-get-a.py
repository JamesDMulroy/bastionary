# -*- coding: utf-8 -*-
import json
import pytest
import requests
from app import create_app
from test.testdata import app_test_data

def test_scim_sync_status_get_ok():
    app = create_app()
    client = app.test_client()
    client.get('/api/scim-sync/status')
    response = client.response
    assert response.status_code == 200
    assert response.json == app_test_data['scim_sync_status']

def test_scim_sync_status_get_invalid():
    app = create_app()
    client = app.test_client()
    client.get('/api/scim-sync/status')
    response = client.response
    assert response.status_code == 404
