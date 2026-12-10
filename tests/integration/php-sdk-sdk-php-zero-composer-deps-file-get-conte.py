import pytest
import sdk
from sdk import php
from app.commands.definitions import (
    PHP_COMMAND_PREFIX,
)

# Test php command
def test_php_command_happy_path():
    # Arrange
    command = f"{PHP_COMMAND_PREFIX} php -v"
    # Act
    result = php.execute(command)
    # Assert
    assert result == ""

# Test php command with non-existent file
def test_php_command_non_existent_file():
    # Arrange
    command = f"{PHP_COMMAND_PREFIX} php non_existent_file.php"
    # Act
    result = php.execute(command)
    # Assert
    assert result == ""
