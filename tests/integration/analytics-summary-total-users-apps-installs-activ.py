# -*- coding: utf-8 -*-

import os
import pytest
import yaml
from tests.utils import get_bastion_client

def test_analytics_summary():
    client = get_bastion_client()
    response = client.get('/api/summary')

    assert response.status_code == 200
    assert response.json()['total_users'] == 1
    assert response.json()['total_apps'] == 1
    assert response.json()['total_installs'] == 1
    assert response.json()['active_licenses'] == 1

def test_analytics_summary_error():
    client = get_bastion_client()
    response = client.get('/api/summary', headers={'X-HTTP-Method-Override': 'PUT'})

    assert response.status_code != 200
