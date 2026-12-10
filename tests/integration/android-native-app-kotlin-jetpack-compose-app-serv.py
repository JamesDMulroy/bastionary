import pytest

def test_push_notification():
    # Arrange
    from sdk.python.bastionary.client import PushNotificationService
    push_service = PushNotificationService()

    # Act
    notification = push_service.get_notification('Hello, World!')
    assert notification == 'Hello, World!'

def test_push_notification_fails():
    # Arrange
    from sdk.python.bastionary.client import PushNotificationService
    push_service = PushNotificationService()

    # Act
    # Simulate network error
    with pytest.raises(Exception):
        push_service.get_notification('Test Notification')
