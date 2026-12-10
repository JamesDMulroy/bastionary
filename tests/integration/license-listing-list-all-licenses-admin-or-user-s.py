# -*- coding: utf-8 -*-

import pytest
import app
import numpy as np

def test_license_list():
    with app.test_context(
        app.definitions.LICENSE_LIST,
        user='admin',
        query='license_list'
    ) as client:
        response = client.get('/licenses')
        assert response.status_code == 200
        assert response.json == app.definitions.LICENSE_LIST_SUCCESS

def test_user_license_list():
    with app.test_context(
        app.definitions.LICENSE_LIST_ALL,
        user='admin',
        query='license_list_all',
        license='example_license_id'
    ) as client:
        response = client.get('/users/1/licenses')
        assert response.status_code == 200
        assert response.json == app.definitions.USER_LICENSE_LIST_SUCCESS

def test_license_list_invalid_user():
    with app.test_context(
        app.definitions.LICENSE_LIST,
        user='invalid_user',
        query='license_list'
    ) as client:
        response = client.get('/licenses')
        assert response.status_code == 401
        assert response.json == app.definitions.LICENSE_LIST_FAIL

def test_license_list_no_licenses():
    with app.test_context(
        app.definitions.LICENSE_LIST,
        user='admin',
        query='license_list'
    ) as client:
        response = client.get('/licenses')
        assert response.status_code == 200
        assert response.json == app.definitions.LICENSE_LIST_EMPTY

def test_license_list_all_no_licenses():
    with app.test_context(
        app.definitions.LICENSE_LIST_ALL,
        user='admin',
        query='license_list_all',
        license='example_license_id'
    ) as client:
        response = client.get('/users/1/licenses')
        assert response.status_code == 200
        assert response.json == app.definitions.USER_LICENSE_LIST_EMPTY
