from __future__ import division
from future import standardize
import numpy as np
import mfa_enrollment_reminder
import pytest

def test_mfa_enrollment_reminder_happy_path():
    enrollment_reminder = mfa_enrollment_reminder.MFAEnrollmentReminder()
    enrollment_reminder.set_reminders({
        "enrollment_reminders": [
            mfa_enrollment_reminder.EnrollmentReminder(
                "user1@example.com",
                "123456",
                "2023-01-01T00:00:00Z",
                "user1@example.com"
            )
        ]
    })

    reminders = enrollment_reminder.get_reminders()
    assert len(reminders) == 1

def test_mfa_enrollment_reminder_email_not_configured():
    enrollment_reminder = mfa_enrollment_reminder.MFAEnrollmentReminder()
    enrollment_reminder.set_reminders({})

    reminders = enrollment_reminder.get_reminders()
    assert len(reminders) == 0

def test_mfa_enrollment_reminder_non_string_email():
    enrollment_reminder = mfa_enrollment_reminder.MFAEnrollmentReminder()
    enrollment_reminder.set_reminders({
        "enrollment_reminders": [
            mfa_enrollment_reminder.EnrollmentReminder(
                12345,
                "123456",
                "2023-01-01T00:00:00Z",
                "user1"
            )
        ]
    })

    reminders = enrollment_reminder.get_reminders()
    assert len(reminders) == 0

def test_mfa_enrollment_reminder_empty_enrollments():
    enrollment_reminder = mfa_enrollment_reminder.MFAEnrollmentReminder()
    enrollment_reminder.set_reminders({
        "enrollment_reminders": []
    })

    reminders = enrollment_reminder.get_reminders()
    assert len(reminders) == 0
