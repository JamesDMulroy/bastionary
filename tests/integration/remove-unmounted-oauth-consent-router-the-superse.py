# -*- coding: utf-8 -*-

import pytest
import requests
import json

from tests.conftest import BaseTest

class TestRemoveUnmountedOAuthConsentRouter(BaseTest):
    def test_success(self):
        resp = self.get('oauth_consent/consent')
        assert resp.status_code == 200
        assert resp.json()['status'] == 'ok'

    def test_fail(self):
        resp = self.get('oauth_consent/consent')
        assert resp.status_code == 404
        assert resp.json()['error'] == 'not_found'
