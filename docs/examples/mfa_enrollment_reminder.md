from mfa_enrollment_reminder import EnrollmentReminder

# Create a custom email template
template = """
Subject: MFA Enrollment Reminder

Dear {username},

Please enroll in MFA to secure your account. 

Enrollment link: {enrollment_link}

Enrollment code: {enrollment_code}

Best, 
{reminder_name}
"""

# Create a reminder for 5 users with custom template
reminders = []
for i in range(5):
    user = f"User {i}"
    reminder = EnrollmentReminder(user, f"user{i}@example.com", ["Password123", "Password123"])
    reminders.append(reminder)

# Send reminders with custom template
for i, reminder in enumerate(reminders):
    enrollment_link = f"https://example.com/enroll/{i}"
    enrollment_code = i * 1234
    reminder.send_reminder(template.format(
        username=reminder.username,
        enrollment_link=enrollment_link,
        enrollment_code=enrollment_code,
        reminder_name=f"Reminder for {reminder.username}",
    ))
