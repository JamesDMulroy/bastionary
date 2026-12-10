"""
# mock_bastionary.py

from unittest.mock import Mock

# Factory function to generate a mock Bastionary instance
def create_bastionary_mock():
    bastionary = Mock()
    bastionary.get_notifications.return_value = []
    bastionary.push_notification.return_value = {}
    bastionary.get_last_notification.return_value = None
    return bastionary

# Factory function to generate a mock Bastionary instance with get_notification_by_id method
def create_bastionary_with_notification_by_id():
    bastionary = create_bastionary_mock()
    bastionary.get_notification_by_id.return_value = {'id': 1, 'message': 'test_message'}
    return bastionary

# Factory function to generate a mock Bastionary instance with multiple get_last_notifications method calls
def create_bastionary_with_last_notifications():
    bastionary = create_bastionary_mock()
    bastionary.get_last_notifications.side_effect = lambda: [[{'id': 1}, {'id': 2}]
    return bastionary
"""
