import pytest
from session_manager import session_manager

@pytest.mark.parametrize("input_data, result", [
    ({"key": "value1"}, "value1"),
    ({"key2": "value2"}, "value2"),
    ({"a": 1, "b": 2, "c": 3, "d": "value"}, "value"),  # edge case: non-unique value in dict
])
def test_get_session_value(input_data, result):
    assert session_manager.get_session_value(input_data, ["key", "key2", "a", "b", "c", "d"]) == result

def test_get_session_value_edge_case_empty_list():
    assert session_manager.get_session_value({"x": "y"}, []) == "y"  # edge case: empty list

def test_get_session_value_edge_case_single_key():
    assert session_manager.get_session_value({"a": "b"}, ["a"]) == "b"  # edge case: single key in list
