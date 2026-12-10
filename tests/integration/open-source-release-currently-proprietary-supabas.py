"""
from typing import List, Dict

import pytest
from fastapi import FastAPI

class TestOpenSource:
    def test_open_source_release_happy_path(self, app: FastAPI):
        # given: open source release is enabled for supabase
        response = app.test_client().get("/healthcheck")

        # then: should be 200 and response should contain open source release info
        assert response.status_code == 200
        assert "open_source_release_info" in response.json

    def test_open_source_release_no_info(self, app: FastAPI):
        # given: open source release is not enabled for supabase
        response = app.test_client().get("/healthcheck")

        # then: should raise 500 internal server error
        assert response.status_code == 500

        # given: we should return an error message related to the missing config
        assert "open source release not enabled for supabase" in response.json["message"]
    """
