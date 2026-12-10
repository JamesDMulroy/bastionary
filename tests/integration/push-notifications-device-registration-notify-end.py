import pytest

# Test that we can register a device and receive a push notification
def test_push_notification_happy_path():
    # Create a test device and register it
    from .utils import DeviceClient, get_test_device
    device = get_test_device()
    client = DeviceClient(device)
    device_id = client.register_device()

    # Send a notification to the test device
    from .utils import send_notification
    send_notification(device_id, 'Hello, world!', 'My channel')

    # Check that the client received the notification
    assert client.last_notification_message == 'Hello, world!'
    assert client.last_notification_token == '123'

# Test that we can't register a device with an invalid API key
def test_push_notification_invalid_api_key():
    # Create a test device with an invalid API key
    from .utils import DeviceClient, get_test_device
    device = get_test_device(' invalid_api_key')
    client = DeviceClient(device)

    # Try to register the device with the invalid API key
    with pytest.raises(Exception):
        client.register_device()
