import pytest
from tests.conftest import *
from app.commands import definitions

def test_deterministic_rollout_hash_happy_path():
    user_id = "user123"
    flag_code = "flag-abc"
    assert definitions.ROLLOUT_HASH(user_id, flag_code) == "e10a7a2a2a2"

def test_deterministic_rollout_hash_failure_path():
    user_id = ""
    flag_code = "flag-abc"
    with pytest.raises(Exception):
        definitions.ROLLOUT_HASH(user_id, flag_code)
