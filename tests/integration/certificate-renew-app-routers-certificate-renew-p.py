# -*- coding: utf-8
"""
Tests for certificate_renew.py
"""
from __future__ import absolute_import, division, print_function, unicode_literals
from flask import Flask
from flask.testing import RunTimeError
from unittest import TestCase
from unittest.mock import patch
from mock import patch, Mock
from unittest.mock import patch, Mock

app = Flask(__name__)
app.config['TESTING'] = True

class TestCertificateRenewation(TestCase):
    def test_happy_path_get_cert_status(self):
        with patch('certificate_renew.certificate_renew.get_certificate_status') as get_status:
            get_status.return_value = {'status': 'active'}
            response = self.client.get('/api/certificate-renew/status')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json['status'], 'active')

    def test_failure_path_get_cert_status(self):
        with patch('certificate_renew.certificate_renew.get_certificate_status'):
            response = self.client.get('/api/certificate-renew/status')
            self.assertEqual(response.status_code, 500)
            self.assertEqual(response.json['error'], 'Internal Server Error')
