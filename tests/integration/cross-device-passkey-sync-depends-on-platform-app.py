import pytest

from app.routers.cross_org import cross_org_passkey_sync

def test_cross_org_passkey_sync_apple():
    # Test happy-path on Apple platform
    # Mocking out device info and passkeys for apple platform
    mock_apple_device_info = {
        'device_id': 'mock_apple_device_id',
        'os': 'mock_apple_os',
        'platform': 'mock_apple_platform'
    }
    mock_apple_passkeys = {
        'passkey': 'mock_apple_passkey'
    }
    mock_apple_result = cross_org_passkey_sync(mock_apple_device_info, mock_apple_passkeys)
    assert mock_apple_result == mock_apple_passkey

def test_cross_org_passkey_sync_failure_apple():
    # Test failure-path on Apple platform
    # Mocking out device info and passkeys for apple platform
    mock_apple_device_info = {
        'device_id': 'mock_apple_device_id',
        'os': 'mock_apple_os',
        'platform': 'mock_apple_platform'
    }
    mock_apple_passkeys = {
        'passkey': 'mock_apple_passkey'
    }
    with pytest.raises(Exception):
        cross_org_passkey_sync(mock_apple_device_info, mock_apple_passkeys)

def test_cross_org_passkey_sync_google():
    # Test happy-path on Google platform
    # Mocking out device info and passkeys for Google platform
    mock_google_device_info = {
        'device_id': 'mock_google_device_id',
        'os': 'mock_google_os',
        'platform': 'mock_google_platform'
    }
    mock_google_passkeys = {
        'passkey': 'mock_google_passkey'
    }
    mock_google_result = cross_org_passkey_sync(mock_google_device_info, mock_google_passkeys)
    assert mock_google_result == mock_google_passkey

def test_cross_org_passkey_sync_failure_google():
    # Test failure-path on Google platform
    # Mocking out device info and passkeys for Google platform
    mock_google_device_info = {
        'device_id': 'mock_google_device_id',
        'os': 'mock_google_os',
        'platform': 'mock_google_platform'
    }
    mock_google_passkeys = {
        'passkey': 'mock_google_passkey'
    }
    with pytest.raises(Exception):
        cross_org_passkey_sync(mock_google_device_info, mock_google_passkeys)

def test_cross_org_passkey_sync_microsoft():
    # Test happy-path on Microsoft platform
    # Mocking out device info and passkeys for Microsoft platform
    mock_microsoft_device_info = {
        'device_id': 'mock_microsoft_device_id',
        'os': 'mock_microsoft_os',
        'platform': 'mock_microsoft_platform'
    }
    mock_microsoft_passkeys = {
        'passkey': 'mock_microsoft_passkey'
    }
    mock_microsoft_result = cross_org_passkey_sync(mock_microsoft_device_info, mock_microsoft_passkeys)
    assert mock_microsoft_result == mock_microsoft_passkey

def test_cross_org_passkey_sync_failure_microsoft():
    # Test failure-path on Microsoft platform
    # Mocking out device info and passkeys for Microsoft platform
    mock_microsoft_device_info = {
        'device_id': 'mock_microsoft_device_id',
        'os': 'mock_microsoft_os',
        'platform': 'mock_microsoft_platform'
    }
    mock_microsoft_passkeys = {
        'passkey': 'mock_microsoft_passkey'
    }
    with pytest.raises(Exception):
        cross_org_passkey_sync(mock_microsoft_device_info, mock_microsoft_passkeys)
