# -*- coding: utf-8 -*-
import pytest

from tests import ab_testing_service

def test_ab_test_success():
    client = ab_testing_service.Client('localhost:8000')

    # Mocked data for happy path
    data = {'name': 'test_feature', 
            'variant_name': 'variant_0'}

    # Create A/B test
    test_result = client.create_experiment(data)
    assert test_result is not None

def test_ab_test_failure():
    client = ab_testing_service.Client('non-existent-host:8000')
    with pytest.raises(Exception):
        client.create_experiment({'name': 'test_feature'})
