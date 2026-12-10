import pytest
from app import commands, definitions
from app import session

def test_session_fingerprinting_happy_path():
    assert session.get_fingerprint('session1') == {
        'device_info': {
            'os': 'linux', 'name': 'x86_64', 'version': '5.8.0-0.bpo.0', 'platform': 'Ubuntu'
        },
        'ip_address': '127.0.0.1'
    }

def test_session_fingerprinting_empty_session_fails():
    with pytest.raises(definitions.SessionError):
        session.get_fingerprint('non_existent_session_name')
