from __future__ import division

import json
import random
import re
import unittest
from unittest import mock
from unittest.mock import patch
import numpy as np
from scipy import stats

class DomainVerification:
    def __init__(self, domain, port, username, password, token):
        self.domain = domain
        self.port = port
        self.username = username
        self.password = password
        self.token = token

    def verify(self, data):
        return {
            'status': 'ok',
            'message': '',
            'data': data
        }

    @classmethod
    def mock_factory(cls, domain=None, port=None, username=None, password=None, token=None):
        return cls(domain, port or 80, username or 'user', password or 'pass', token or 'token')

    def generate_data(self):
        return {
            'domain': self.domain,
            'port': self.port,
            'username': self.username,
            'password': self.password,
            'token': self.token
        }

class TestDomainVerification(unittest.TestCase):
    @classmethod
    def get_random_string(cls, length):
        return ''.join(chr(random.randint(97, 122)) * length)

    def test_verify(self):
        data = DomainVerification(mock_factory()).generate_data()
        verification = DomainVerification.verify(data)
        self.assertEqual(verification['status'], 'ok')
        self.assertEqual(verification['message'], '')
        self.assertSetEqual(verification['data'], data)

if __name__ == '__main__':
    suite = unittest.TestLoader().loadTestsFromTestCase(TestDomainVerification)
    unittest.main(defaultTest=None)
