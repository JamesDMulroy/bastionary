# pytest -c
import pytest
import requests
from app.routers.packet_capture import PacketCapture

def test_get_packet_capture_status():
    response = requests.get('/api/packet-capture/status')
    assert response.status_code == 200

def test_get_packet_capture_status_not_found():
    response = requests.get('/api/packet-capture/nonexistent-status')
    assert response.status_code == 404
