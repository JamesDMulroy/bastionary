import pytest
from typing import List

from app import definitions, commands, utils

class TestPerUserTargeting:
    def test_per_user_targeting_happy_path(self):
        # Given
        user_id = 1

        # When
        overrides = {'key1': 'value1', 'key2': 'value2'}
        result = commands.per_user_targeting(user_id, overrides)

        # Then
        assert result == overrides

    def test_per_user_targeting_empty_override(self):
        # Given
        user_id = 1

        # When
        result = commands.per_user_targeting(user_id, {})

        # Then
        assert result is None

    def test_per_user_targeting_nonexistent_user(self):
        # Given
        non_existent_user_id = 999

        # When
        overrides = {'key1': 'value1', 'key2': 'value2'}
        result = commands.per_user_targeting(non_existent_user_id, overrides)

        # Then
        assert result is None

    def test_per_user_targeting_invalid_input(self):
        # Given
        user_id = 1

        # When
        result = commands.per_user_targeting(user_id, ['key1', 'value1'])

        # Then
        assert result is None
