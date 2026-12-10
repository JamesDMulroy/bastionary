#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest

from bastion import App, Client, Version

def test_version_listing_happy():
    app = App('my_app')
    assert app.versions == []

def test_version_listing_failure():
    app = App('my_app')
    try:
        app.versions = ['v1.0']
        assert app.versions == []
    except Exception as e:
        assert False

    client = Client('my_app')
    try:
        client.versions == []
        assert False
    except Exception as e:
        assert True
