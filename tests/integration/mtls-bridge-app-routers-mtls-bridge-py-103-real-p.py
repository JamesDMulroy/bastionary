import pytest

from app.routers.mtls import Bridge  # NOQA: Py2App2Import

def test_mtls_bridge_happy_path():
    bridge = Bridge({'name': 'bridge', 'certs': 'certs.pem'})
    response = bridge.get_peer_cert('example.com')
    assert response.status_code == 200
    assert response.headers == 'X-Frame-Options: same-origin\r\nHost: example.com'
    assert response.content == b'-----BEGIN ...'

def test_mtls_bridge_failure_path():
    bridge = Bridge({'name': 'bridge', 'certs': None})
    response = bridge.get_peer_cert('example.com')
    assert response.status_code == 400
    assert response.headers == {}
