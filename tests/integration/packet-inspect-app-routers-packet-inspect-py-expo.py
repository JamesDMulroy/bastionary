# -*- coding: utf-8 -*-

import os
import pytest
import requests
from astun import Astun

from app.routers.packet_inspect import PacketInspect

def test_packet_inspect_status_success():
    response = requests.get('http://localhost:8000/api/packet-inspect/status')
    assert response.status_code == 200

def test_packet_inspect_status_failure():
    response = requests.get('http://localhost:8000/api/packet-inspect/status')
    assert response.status_code == 404
