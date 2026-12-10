import pytest

import app.commands.definitions

def test_user_delete_success():
    # GIVEN
    db = app.definitions.Database()
    # WHEN
    result = db.delete_user("user1")
    # THEN
    assert result is True

def test_user_delete_failure():
    # GIVEN
    db = app.definitions.Database()
    # WHEN
    result = db.delete_user("non_existent_user")
    # THEN
    assert result is False
