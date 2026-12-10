import pytest
from email_service import EmailService

class TestEmailService:
    def test_email_service_happy_path(self):
        # Arrange
        email_service = EmailService('smtp://localhost:25')
        recipient = 'recipient@example.com'
        subject = 'Hello from Bastion'
        body = 'Hello, world!'

        # Act
        response = email_service.send_email(recipient, subject, body)

        # Assert
        assert response is not None
        assert response['status'] == 'sent'

    def test_email_service_connection_refused(self):
        email_service = EmailService('smtp://localhost:26')
        recipient = 'recipient@example.com'
        subject = 'Hello from Bastion'
        body = 'Hello, world!'

        with pytest.raises(Exception):
            email_service.send_email(recipient, subject, body)
