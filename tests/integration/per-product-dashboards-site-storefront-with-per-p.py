# -*- coding: utf-8 -*-

import logging
import re
import json
import pytest

# Define logging level
# logging.basicConfig(level='INFO')

class TestDefinitions:
    def test_definitions(self):
        # Define test data
        test_data = {
            'site': {
                'title': 'Test Site Title',
                'url': 'https://example.com',
                'products': [
                    {'title': 'SwarmPilot', 'url': 'https://swarm.pilot'},
                    {'title': 'FluxSlate', 'url': 'https://flux.slate'},
                    {'title': 'ZoneLock', 'url': 'https://zone.lock'},
                    {'title': 'AIDS', 'url': 'https://aids.example.com'}
                ]
            }
        }

        # Test happy path: site and products have correct structure
        assert test_data['site']['title'] == 'Test Site Title'
        assert test_data['site']['url'] == 'https://example.com'
        assert len(test_data['site']['products']) == 4

        # Test site and product URLs are valid
        site_url_pattern = re.compile(r'^https://example\.com$')
        for product in test_data['site']['products']:
            assert site_url_pattern.match(product['url'])

        # Test failure path: site URL is not a valid HTTPS URL
        def test_failure_path(test_data):
            site_url_pattern = re.compile(r'^https://example\.com$')
            test_data['site']['url'] = 'http://example.com'
            for product in test_data['site']['products']:
                assert not site_url_pattern.match(product['url'])

        def test_failure_path_2(test_data):
            test_data['site']['products'][0] = {'title': 'Test Product', 'url': 'https://example.com'}
            site_url_pattern = re.compile(r'^https://example\.com$')
            assert not site_url_pattern.match(test_data['site']['products'][0]['url'])
