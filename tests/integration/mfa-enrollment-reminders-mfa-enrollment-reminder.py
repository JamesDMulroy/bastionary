import pytest
from app.services.mfa_enrollment_reminder import MFAService
from datetime import timedelta

def test_needs_mfa_reminder(mfa_service):
    reminder = MFAService()
    reminder.set_reminder("Hello, please enroll in MFA!")
    result = reminder.needs_mfa_reminder()
    assert result == 0

def test_send_reminder(mfa_service):
    reminder = MFAService()
    reminder.set_reminder("Please enroll in MFA!")
    result = reminder.send_reminder()
    assert result == "Reminder sent: Please enroll in MFA!"

def test_bulk_send_reminders(mfa_service):
    reminder = MFAService()
    reminder.set_reminder("Please enroll in MFA!")
    reminder.bulk_send_reminders(7, 10)  # 7 users in 10 days
    result = reminder.get_sent_reminders()
    assert result == 7

def test_bulk_send_reminders_cooldown(mfa_service):
    reminder = MFAService()
    reminder.set_reminder("Please enroll in MFA!")
    reminder.bulk_send_reminders(7, 10)  # 7 users in 10 days
    reminder.set_reminder("Please enroll in MFA! (again)")
    with pytest.raises(Exception):
        reminder.bulk_send_reminders(3, 1)  # 3 users in 1 day, which is too soon
