"""
import pytest

from app import services
from app import config

def test_trusted_device_trust(trusted_device_id, trusted_device_name, client_id):
    # Create a new trusted device
    services.TrustedDevicesService().create(
        trusted_device_id=trusted_device_id,
        name=trusted_device_name,
        client_id=client_id
    )

    # Verify it exists
    assert services.TrustedDevicesService().get(trusted_device_id).exists()

    # Revoke it
    services.TrustedDevicesService().revoke(trusted_device_id)

    # Verify it's revoked
    assert not services.TrustedDevicesService().get(trusted_device_id).exists()

def test_device_fingerprint_match(client_id):
    # Add a trusted device
    trusted_device_id = "device-123"
    services.TrustedDevicesService().create(
        trusted_device_id=trusted_device_id,
        name="Test Trusted Device",
        client_id=client_id
    )

    # Generate a new client device fingerprint
    new_fingerprint = services.TrustedDevicesService().get(trusted_device_id).fingerprint

    # Try to match a non-matching fingerprint
    assert not services.TrustedDevicesService().is_trusted(
        client_id=client_id,
        fingerprint="non-matching-fingerprint"
    )

    # Try to match a matching fingerprint
    assert services.TrustedDevicesService().is_trusted(
        client_id=client_id,
        fingerprint=new_fingerprint
    )

    # Revoke the trusted device
    services.TrustedDevicesService().revoke(trusted_device_id)

    # Try to match again
    assert not services.TrustedDevicesService().is_trusted(
        client_id=client_id,
        fingerprint=new_fingerprint
    )

def test_trusted_device_revoke(client_id):
    # Add a trusted device
    trusted_device_id = "device-123"
    services.TrustedDevicesService().create(
        trusted_device_id=trusted_device_id,
        name="Test Trusted Device",
        client_id=client_id
    )

    # Revoke it
    services.TrustedDevicesService().revoke(trusted_device_id)

    # Verify it's revoked
    assert not services.TrustedDevicesService().get(trusted_device_id).exists()

def test_trusted_device_list(client_id):
    # Add a trusted device
    trusted_device_id = "device-123"
    services.TrustedDevicesService().create(
        trusted_device_id=trusted_device_id,
        name="Test Trusted Device",
        client_id=client_id
    )

    # List all trusted devices
    trusted_devices = services.TrustedDevicesService().list()

    # Verify it's in the list
    assert trusted_device_id in [d["id"] for d in trusted_devices]
    """
