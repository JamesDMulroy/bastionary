from __future__ import absolute_import
from __future__ import division
from __future__ import print_function
import logging
import unittest
import mock
import os
import sys
import tempfile
import pytest
import numpy as np
import requests
import time
import datetime
import ast
import re
import json
from test_base import TestBase
from test_base import TEST_CONFIG
from bastion import access_control
from bastion import util

class TestGeoIPBlocking(TestBase):
    def test_add_country_block_happy_path(self):
        # Arrange
        self.mock_request()
        self.mock_country_blocks()
        self.mock_services()

        # Act
        access_control.add_country_block('US', 1)
        response = self.send.petition()
        self.assertEqual(response.status_code, 200)

    def test_add_country_block_failure_path(self):
        # Arrange
        self.mock_request()
        self.mock_services()

        # Act
        access_control.add_country_block('US', 1)
        response = self.send.petition()

        # Assert
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json['message'], 'country US is not allowed')

    def mock_request(self):
        # Mock the request
        self.mocked_request['method'] = 'GET'
        self.mocked_request['url'] = 'https://example.com/path'
        self.mocked_request['headers'] = {'X-Forwarded-For': '192.0.2.1'}

    def mock_country_blocks(self):
        # Mock country blocks
        self.country_blocks['US'] = ['block1', 'block2']

    def mock_services(self):
        # Mock services
        self.services['http'] = {
            'rules': {
                'add_country_block': {
                    'allowed_countries': ['US'],
                    'block_list': []
                }
            }
        }
