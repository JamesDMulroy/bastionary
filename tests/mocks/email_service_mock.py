"""
from email_service import EmailService

def mock_email_service():
    return EmailService(
        send_email=lambda sender, receiver, subject, content: None,
        get_sent_emails=lambda: None
    )

def mock_email_service_with_sent_email():
    email_service = mock_email_service()
    return email_service, [
        {
            'to': 'receiver@example.com',
            'subject': 'Test email subject',
            'body': 'Test email body'
        },
        {
            'to': 'receiver2@example.com',
            'subject': 'Another test email subject',
            'body': 'Another test email body'
        }
    ]

def mock_email_service_with_email_sent():
    email_service = mock_email_service()
    return email_service, [
        'Test email sent to receiver@example.com subject: Test email subject'
    ]

def mock_email_service_with_email_sent_count():
    email_service = mock_email_service()
    return email_service, 2

def mock_email_service_with_sent_emails():
    email_service = mock_email_service()
    return email_service, [
        {
            'to': 'receiver@example.com',
            'subject': 'Test email subject',
            'body': 'Test email body'
        }
    ]

def mock_email_service_with_sent_email_error():
    email_service = mock_email_service()
    return email_service, 'Error sending email'

def mock_email_service_with_send_email_error():
    email_service = mock_email_service()
    return email_service, 'Error sending email'

def mock_email_service_with_get_sent_emails_error():
    email_service = mock_email_service()
    return email_service, 'Error getting sent emails'
"""
