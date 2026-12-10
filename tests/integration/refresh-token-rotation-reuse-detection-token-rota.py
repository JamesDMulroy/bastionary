# test_token_rotation.py

import pytest
from datetime import datetime
from typing import Dict
from app.commands.definitions import RefreshTokenRecord, CommandFailed

# Mocks
from unittest.mock import MagicMock
from tests import mock_app, mock_db

# Constants
TEST_REFRESH_TOKEN = 'mock-token'
TEST_USER_ID = 1
TEST_REFRESH_TOKEN_VALID = True
TEST_REFRESH_TOKEN_INVALID = False

# Helper
def generate_token_record(token: str, user_id: int, valid: bool) -> RefreshTokenRecord:
    return RefreshTokenRecord(token=token, user_id=user_id, valid=valid)

# Test fixture
def test_token_rotation_valid() -> RefreshTokenRecord:
    mock_app.get_refresh_token = MagicMock(return_value=TEST_REFRESH_TOKEN)
    record = generate_token_record(TEST_REFRESH_TOKEN, TEST_USER_ID, TEST_REFRESH_TOKEN_VALID)
    return record

def test_token_rotation() -> None:
    # Setup
    refresh_token_record = test_token_rotation_valid()

    # Given: token is valid
    refresh_token_record.valid = TEST_REFRESH_TOKEN_VALID

    # When: refresh token rotation is attempted
    result = refresh_token_record.refresh()

    # Then: new record should be created with same user id and new token
    new_record = result.refresh_token_record
    assert new_record.user_id == TEST_USER_ID
    assert new_record.token != TEST_REFRESH_TOKEN

    # Given: token is invalid
    refresh_token_record.valid = TEST_REFRESH_TOKEN_INVALID

    # When: refresh token rotation is attempted
    result = refresh_token_record.refresh()

    # Then: CommandFailed exception is raised
    with pytest.raises(CommandFailed):
        result.refresh_token_record
