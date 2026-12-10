import pytest

# Happy path: a normal login with no suspicious activity
@pytest.mark.integration_test
def test_no_suspicious_login(anomaly_detection_service, normal_login):
    # Set up the service
    anomaly_detection_service.setup(normal_login)

    # Simulate a normal login
    result = anomaly_detection_service.login(normal_login)

    # Check the result
    assert result.suspicious == False

# Failure path: a login with suspicious activity
@pytest.mark.integration_test
def test_suspicious_login(anomaly_detection_service, suspicious_login):
    # Set up the service
    anomaly_detection_service.setup(suspicious_login)

    # Simulate a login with suspicious activity
    result = anomaly_detection_service.login(suspicious_login)

    # Check the result
    assert result.suspicious == True

# Helper class for a normal login
class NormalLogin:
    def __init__(self, username, password):
        self.username = username
        self.password = password

    def get_fingerprint(self):
        return f"{self.username}-{self.password}"

# Helper class for a suspicious login
class SuspiciousLogin:
    def __init__(self, username, password):
        self.username = username
        self.password = password

    def get_fingerprint(self):
        return f"{self.username}-{self.password}"
