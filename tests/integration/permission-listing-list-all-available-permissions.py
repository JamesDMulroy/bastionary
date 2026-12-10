from __future__ import division, print_function
import pytest
from unittest import mock
from flask import Flask, current_app, g
from flask import current_app as app

def test_permission_listing(app):
    with app.test_request_context().push():
        res = app.url_map
        for rule in res:
            if rule.endpoint == 'perms:perms_list':
                response = app.get(url_for(rule.endpoint, _external=True))
                assert 'category' in response.json
                assert 'perms' in response.json
                assert response.json['perms']
            else:
                assert False

def test_permission_listing_fail(app):
    with app.test_request_context().push():
        res = app.url_map
        for rule in res:
            if rule.endpoint == 'perms:perms_list':
                response = app.get(url_for(rule.endpoint, _external=True))
                assert response.status_code == 401

def test_permission_listing_filter_category(app):
    with app.test_request_context().push():
        res = app.url_map
        for rule in res:
            if rule.endpoint == 'perms:perms_list':
                response = app.get(url_for(rule.endpoint, _external=True, filters='category:admin'))
                assert 'perms' in response.json
                assert 'admin' in response.json['perms']
            else:
                assert False
