import pytest

from bastion.session_alerts import SessionAlertsRouter
from unittest.mock import patch, Mock

def test_session_alerts_happy_path():
    # Arrange
    class MockSessionAlertsService:
        def __init__(self):
            self.alerts = []

        def add_alert(self, alert):
            self.alerts.append(alert)

    class MockSessionAlertsConfig:
        def __init__(self):
            self.enabled = True

    alert_service = MockSessionAlertsService()
    router = SessionAlertsRouter(alert_service, MockSessionAlertsConfig())

    # Act
    alert = {'message': 'test alert', 'severity': 'info'}
    router.add_alert(alert)

    # Assert
    assert alert_service.alerts == [alert]

def test_session_alerts_failure_path_disabled():
    # Arrange
    class MockSessionAlertsService:
        def __init__(self):
            self.alerts = []

        def add_alert(self, alert):
            self.alerts.append(alert)

    class MockSessionAlertsConfig:
        def __init__(self):
            self.enabled = False

    alert_service = MockSessionAlertsService()
    router = SessionAlertsRouter(alert_service, MockSessionAlertsConfig())

    # Act
    alert = {'message': 'test alert', 'severity': 'info'}
    router.add_alert(alert)

    # Assert
    assert alert_service.alerts == []
