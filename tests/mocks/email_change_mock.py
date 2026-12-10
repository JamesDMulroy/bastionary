from __future__ import division
import numpy as np
from scipy import stats
import unittest

def generate_random_email():
    return f"random_email+{np.random.randint(1, 1000)}@example.com"

def generate_real_email():
    return "john.doe@example.com"

def generate_bounced_email():
    return "bounced+12345@bounced.example.com"

def generate_spam_email():
    return "spam@bounced.example.com"

def generate_email_change_request(email, reason=""):
    return {
        "from": email,
        "to": "john.doe@example.com",
        "reason": reason
    }

class EmailChangeTestCase(unittest.TestCase):
    def test_email_change_request(self):
        random_email = generate_random_email()
        self.assertEqual(email_change_request(random_email, "Test reason").values(), 
                    [random_email, "john.doe@example.com", "Test reason"])

    def test_bounced_email_change_request(self):
        bounced_email = generate_bounced_email()
        self.assertEqual(email_change_request(bounced_email, "").values(), 
                    ["bounced+12345@bounced.example.com", "john.doe@example.com", ""])

    def test_spam_email_change_request(self):
        spam_email = generate_spam_email()
        self.assertRaises(ValueError, 
                    email_change_request, spam_email, "")

    def test_real_email_change_request(self):
        real_email = generate_real_email()
        self.assertEqual(email_change_request(real_email, "Test reason").values(), 
                    [real_email, "john.doe@example.com", "Test reason"])

def email_change_request(email, reason=""):
    if email == generate_bounced_email():
        raise ValueError("Cannot change email of a bounced email")
    if email == generate_spam_email():
        raise ValueError("Cannot change email of a spam email")
    return {"from": email, "to": "john.doe@example.com", "reason": reason}
