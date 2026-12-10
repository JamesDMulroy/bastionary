# -*- coding: utf-8 -*-
import json
import os
import pytest
from pathlib import Path
from typing import Dict, List
from unittest.mock import Mock
from services.email_otp import EmailOTPServices
from routers.email_otp import EmailOTPRouter

class TestEmailOTPFixture:
    def setup(self):
        self.mock_smtp = Mock()
        self.mock_smtp.configure_mock(return_value=[{"auth_token": "test_token"}])

        self.email_otp = EmailOTPServices(smtp_service=self.mock_smtp)
        self.router = EmailOTPRouter(email_otp=self.email_otp)

    def test_happy_path(self):
        # given:
        user_id = 12345
        otp_code = "test_otp_code"
        # when:
        auth_token = self.router.generate_auth_token(
            user_id, otp_code, self.email_otp.generate_code(user_id)
        )
        # then:
        assert auth_token == "test_token"

    def test_failure_path_invalid_otp_code(self):
        # given:
        user_id = 12345
        otp_code = ""
        # when:
        with pytest.raises(Exception):
            self.router.generate_auth_token(user_id, otp_code, self.email_otp.generate_code(user_id))
        # then:
            # assert False (test will fail)

    def test_failure_path_otp_code_generation_failure(self):
        # given:
        user_id = 12345
        otp_code = "test_otp_code"
        self.mock_smtp.return_value = [Exception]
        # when:
        with pytest.raises(Exception):
            self.router.generate_auth_token(user_id, otp_code, self.email_otp.generate_code(user_id))
        # then:
            # assert False (test will fail)
