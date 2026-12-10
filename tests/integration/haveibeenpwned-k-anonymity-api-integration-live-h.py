# -*- coding: utf-8 -*-

import logging
import pytest
import requests
from app.config import settings
from app.commands import HIBPRangeAPICommand

def test_hibp_range_api_happy_path():
    # Given
    command = HIBPRangeAPICommand(settings['HIBP_API'])
    response = command.execute()

    # When/Then
    assert response == "success"

def test_hibp_range_api_invalid_api_key_fails():
    # Given
    command = HIBPRangeAPICommand(' invalid_key ')
    response = command.execute()

    # Then
    assert response == "error: API error 401: Unauthorized"
