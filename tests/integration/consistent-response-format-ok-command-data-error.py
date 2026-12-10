# -*- coding: utf-8 -*-
import pytest
from app import responses, definitions

def test_consistent_response_format():
    # Happy path test
    assert definitions.is_valid_response(responses.ok_response()) == True
    assert responses.json_response('ok') == {'ok': 'OK', 'data': 'example data', 'error': None}
    assert responses.json_response('error') == {'ok': None, 'data': 'example data', 'error': 'ERROR'}
    assert responses.json_response('error', 'Error message') == {'ok': None, 'data': 'example data', 'error': 'Error message'}

    # Failure path test
    assert definitions.is_valid_response(responses.error_response()) == False
    assert responses.json_response('error') == {'ok': None, 'error': 'ERROR'}
    assert responses.json_response('error', 'Error message') == {'ok': None, 'error': 'Error message'}
