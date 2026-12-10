# -*- coding: utf-8 -*-

from . import utils

def test_custom_claims_happy_path():
    custom_claims = {"name": "John", "age": 30, "city": "New York"}
    expected_json = '{"name": "John", "age": 30, "city": "New York"}'
    assert custom_claims.to_json() == expected_json

def test_custom_claims_empty_dict():
    custom_claims = {}
    expected_json = '{}'
    assert custom_claims.to_json() == expected_json

def test_custom_claims_single_value():
    custom_claims = {"name": "John"}
    expected_json = '{"name": "John"}'
    assert custom_claims.to_json() == expected_json

# vim: set fileencoding=utf-8:
