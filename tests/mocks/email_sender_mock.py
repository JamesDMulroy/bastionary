# This is a simple mock factory for the email_sender module.

import unittest
import random

class EmailSenderMock:
    def __init__(self, subject, sender, body):
        self.subject = subject
        self.sender = sender
        self.body = body

    def send(self):
        return self

class EmailSenderFactory:
    def __init__(self):
        self.count = 0

    def new_email_sender(self, subject, sender, body):
        return EmailSenderMock(subject, sender, body)

factory = EmailSenderFactory()

def factory_email_sender(*args):
    return factory.new_email_sender(*args)

def mock_email_sender(*args):
    if len(args) == 3:
        return EmailSenderMock(args[0], args[1], args[2])
    else:
        return None

def mock_email_sender_with_random_body(*args):
    sender = args[0]
    subject = args[1]
    if len(args) == 3:
        return EmailSenderMock(subject, sender, ''.join(random.choice('abcdefghijklmnopqrstuvwxyz') * 100))
    else:
        return None
