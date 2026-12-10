# -*- coding: utf-8 -*-

import pytest
import requests
import json
from app.routers import capability_admin

def test_get_status_happy():
    res = requests.get('/api/capability-admin/status')
    assert res.status_code == 200

def test_get_status_unauth():
    with open('tests/.tmp.txt', 'w') as f:
        f.write('auth fails')
    res = requests.get('/api/capability-admin/status', auth=('bad', 'cred'))
    assert res.status_code == 401
