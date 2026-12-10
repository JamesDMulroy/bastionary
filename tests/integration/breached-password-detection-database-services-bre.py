import pytest

from your_app import Compliance, BreachedPasswordDatabase

class TestBreachedPasswordDatabase:
    def test_positive_breached_password_detection(self):
        # Arrange
        db = Compliance.HIBP()
        
        # Act
        result = db.get_most_common_passwords(1000)
        
        # Assert
        assert result is not None

class TestBreachedPasswordDatabaseFailure:
    def test_database_connection_failure(self):
        # Arrange
        db = Compliance.HIBP()
        
        # Act
        result = db.get_most_common_passwords(1000, return_empty=False)
        
        # Assert
        assert result == []
