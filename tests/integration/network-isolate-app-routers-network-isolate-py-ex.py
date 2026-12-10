# -*- coding: utf-8 -*-
import unittest
import json
import requests
from unittest import TestCase, main

class TestNetworkIsolate(TestCase):
    def test_network_isolate_happy_path(self):
        url = 'http://localhost:8000/api/network-isolate/status'
        response = requests.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Content-Type'], 'application/json')
        self.assertEqual(response.json()['status'], 'ok')

    def test_network_isolate_no_server_running(self):
        url = 'http://localhost:8000/api/network-isolate/status'
        response = requests.get(url)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.headers['Content-Type'], 'application/json')
        self.assertEqual(response.json()['message'], 'No server available')
        
if __name__ == '__main__':
    main()
