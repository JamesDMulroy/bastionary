# -*- coding: utf-8 -*-
import pytest
from unittest.mock import patch
from bastionpy import Service, get_service

def test_get():
    with patch('builtins.print') as m:
        service = Service(id=123, name='example_service', status='active')
        get_service(service=service)
        m.assert_called_with('Service 123 (active) - example_service\n')

def test_get_none():
    get_service(service=None)
    # assert False
