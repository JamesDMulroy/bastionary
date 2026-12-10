import os
import pytest
import shutil
from pathlib import Path
from app import commands

class TestUserDeactivation:
    def test_deactivate_user_success(self):
        # Given
        user = "test_user"
        # When
        result = commands.deactivate_user(user)
        # Then
        assert result == True

    def test_deactivate_user_failure(self):
        # Given
        user = "test_user"
        # When
        result = commands.deactivate_user(user)
        # Then
        assert result == False
