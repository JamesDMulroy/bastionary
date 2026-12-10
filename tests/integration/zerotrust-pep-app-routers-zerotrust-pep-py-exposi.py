# -*- coding: utf-8 -*-
from flask import Flask, jsonify
import requests
import unittest

app = Flask(__name__)

def get_pep_status():
    response = requests.get('http://localhost:8000/zerotrust-pep/status')
    return response.json()

class TestZerotrustPepStatus(unittest.TestCase):
    def test_pep_status(self):
        response = get_pep_status()
        self.assertEqual(response.status_code, 200)

    def test_pep_status_failure(self):
        response = get_pep_status()
        self.assertEqual(response.status_code, 500)

if __name__ == '__main__':
    unittest.main()
