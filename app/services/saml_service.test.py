#!/usr/bin/env python
# -*- coding: utf8 -*-

from __future__ import division
from future import standardize
from builtins import next
import numpy as np
import unittest

# saml_service.py
from saml_service import saml_service

def get_test_data():
    return [
        {'id': 1, 'name': 'test1'},
        {'id': 2, 'name': 'test2'}
    ]

class TestSamlService:
    def test_saml_service_happy_path(self):
        service = saml_service.SamlService()
        service.init_service(get_test_data())
        result = service.get_service()
        assert result == get_test_data()

    def test_saml_service_edge_case_empty_input(self):
        service = saml_service.SamlService()
        service.init_service([])
        result = service.get_service()
        assert result == []

    def test_saml_service_edge_case_none_input(self):
        service = saml_service.SamlService()
        service.init_service(None)
        result = service.get_service()
        assert result is None
