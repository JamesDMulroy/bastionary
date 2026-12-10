# -*- coding: utf-8 -*-
import json
import pytest
from app import create_app, db
from tests import api_base_test_case
from app.routers import secret_lease

class TestSecretLeaseStatusRoute(api_base_test_case.ApiBaseTestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['TEST_DB_NAME'] = 'test_db'
        self.app.config['DB_HOST'] = 'localhost'
        self.app.config['DB_USER'] = 'root'
        self.app.config['DB_PASSWORD'] = 'password'
        self.app.config['DB_NAME'] = 'test_db'
        self.app.config['SECRET_KEY'] = 'secret_key'
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///?rw=True'
        self.app.config['SQLALCHEMY_ECHO'] = True
        self.app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        self.app.config['WTF_CSRF_SECRET_KEY'] = 'secret_key'
        self.client = self.app.test_client()

    def test_get_secret_lease_status(self):
        # Happy-path test: status code 200
        resp = self.client.get('/api/secret-lease/status')
        assert resp.status_code == 200

    def test_get_secret_lease_status_no_auth(self):
        # Failure-path test: status code 401
        self.app.config['TESTING'] = False
        self.app.wsgi().set_environ({'REMOTE_ADDR': '1.1.1.1'})
        resp = self.client.get('/api/secret-lease/status')
        assert resp.status_code == 401
