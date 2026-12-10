# -*- coding: utf-8 -*-
import pytest

from app import social_auth
from app.services import social_auth
from tests.integration.utils import get_test_user

class TestGoogleOAuth2:
    def test_google_oauth2(self):
        # Happy path: existing user
        user1 = get_test_user()
        response1 = social_auth.login(user1['id'])
        assert response1 is not None
        assert response1['access_token'] is not None

    def test_google_oauth2_new_user(self):
        # Failure path: non-existent user
        response2 = social_auth.login(12345)
        assert response2 == 'User not found'

# vim: ts=4:sw=4:sts=4:et:cinoptions=0:tw=0:ai:et:sta:
