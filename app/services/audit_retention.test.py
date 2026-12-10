# -*- coding: utf-8 -*-

from __future__ import division

from ast import RaisingException

from . import audit_retention
from . import helpers

def test_audit_retention_happy_path():
    # Create a dummy dataset
    data = {
        'data': {
            'features': [
                {'name': 'feature_0', 'value': 10.0, 'unit': 's'},
                {'name': 'feature_1', 'value': 20.0, 'unit': 's'},
            ],
            'metadata': {'version': '2.0'},
        },
        'result': {}
    }
    # Call audit_retention with the dummy dataset
    result = audit_retention.audit_retention(data)
    assert result == {
        'result': 'OK'
    }
    # Check that the audit was recorded in the result
    assert result['result'] == 'OK'
    # Check that the audit result was recorded in the dataset
    assert data['result'] == {'status': 'OK'}

def test_audit_retention_missing_features():
    # Create a dummy dataset with missing features
    data = {
        'data': {
            'features': [
                {'name': 'feature_0', 'value': 10.0, 'unit': 's'},
            ],
            'metadata': {'version': '2.0'},
        },
        'result': {}
    }
    # Call audit_retention with the dummy dataset
    result = audit_retention.audit_retention(data)
    assert result == {
        'result': 'Missing features'
    }
    # Check that the audit was recorded in the result
    assert result['result'] == 'Missing features'
    # Check that the audit result was recorded in the dataset
    assert data['result'] == {'status': 'Missing features'}

def test_audit_retention_incorrect_version():
    # Create a dummy dataset with incorrect metadata version
    data = {
        'data': {
            'features': [
                {'name': 'feature_0', 'value': 10.0, 'unit': 's'},
                {'name': 'feature_1', 'value': 20.0, 'unit': 's'},
            ],
            'metadata': {'version': '1.0'},
        },
        'result': {}
    }
    # Call audit_retention with the dummy dataset
    result = audit_retention.audit_retention(data)
    assert result == {
        'result': 'Invalid metadata version'
    }
    # Check that the audit was recorded in the result
    assert result['result'] == 'Invalid metadata version'
    # Check that the audit result was recorded in the dataset
    assert data['result'] == {'status': 'Invalid metadata version'}
