import pytest

from app import services as feature_flags

def test_eq_feature_flag_feature_value_equals():
    config = {
        "segment": {
            "rules": [
                {"name": "test_feature_flag", "target": "my_value", "op": "eq", "val": "hello"}
            ]
        }
    }
    assert feature_flags.get_target_value(config, "my_key") == "hello"

def test_eq_feature_flag_feature_value_not_equal():
    config = {
        "segment": {
            "rules": [
                {"name": "test_feature_flag", "target": "my_value", "op": "eq", "val": "hello"}
            ]
        }
    }
    assert feature_flags.get_target_value(config, "my_key") == "not a match"
