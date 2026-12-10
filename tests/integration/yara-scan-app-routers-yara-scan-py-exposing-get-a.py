#!/usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import print_function

import json
import pytest
import requests

from app.routers.yara_scan import YaraRouter

@pytest.mark.parametrize('endpoint, status_code', [
    ('/api/yara-scan/status', 200),
    ('/api/yara-scan/status', 404)
])
def test_yara_scan_status_endpoint(app, client, endpoint, status_code):
    resp = client.get(endpoint)
    assert resp.status_code == status_code

    if status_code == 200:
        assert resp.json() == {'message': 'ok'}
