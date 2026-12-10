"""
# Email OTP Factory
from typing import Callable
import uuid

def email_factory() -> callable:
    def generate_email(subject: str, message: str, sender: str, recipient: str, date: str, time: str) -> tuple:
        return (subject, message, sender, recipient, date, time)
    return generate_email

def email_otp_factory() -> tuple:
    subject = "Test Email"
    message = "This is a test email"
    sender = "sender@example.com"
    recipient = "recipient@example.com"
    date = "2023-02-20"
    time = "13:30"
    return (subject, message, sender, recipient, date, time)

def multiple_email_otp_factory() -> list:
    result = []
    for i in range(10):
        subject = f"Test Email {i}"
        message = "This is a test email"
        sender = f"sender_{i}@example.com"
        recipient = "recipient@example.com"
        date = "2023-02-20"
        time = "13:30"
        result.append((subject, message, sender, recipient, date, time))
    return result
"""

from email.parser import EmailParser
from datetime import datetime

class EmailFixture:
    def __init__(self, subject: str, message: str, sender: str, recipient: str, date: str, time: str):
        self.subject = subject
        self.message = message
        self.sender = sender
        self.recipient = recipient
        self.date = date
        self.time = time

    def __str__(self):
        return f"Subject: {self.subject}\n" \
               f"From: {self.sender}\n" \
               f"To: {self.recipient}\n" \
               f"Date: {self.date}\n" \
               f"Time: {self.time}\n" \
               f"{self.message}"

def email_fixture_factory() -> EmailFixture:
    subject = "Test Email"
    message = "This is a test email"
    sender = "sender@example.com"
    recipient = "recipient@example.com"
    date = "2023-02-20"
    time = "13:30"
    return EmailFixture(subject, message, sender, recipient, date, time)
