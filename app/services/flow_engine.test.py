#!/usr/bin/env python
import pytest
from bastion.flow_engine import FlowEngine

@pytest.mark.parametrize("input_data, expected_output", [
    (
        {"data": 1, "id": 2, "flow": {"id": "foo"}},
        {"data": 1, "id": 2, "flow": "id:foo"}
    ),
    (
        {"data": 1, "id": "foo", "flow": {"id": 2}},
        {"data": 1, "id": "foo", "flow": "id:2"}
    ),
    (
        {"data": 1, "id": 1, "flow": {"id": 1}},
        "error: duplicate id in flow"
    )
])
def test_flow_engine(input_data, expected_output):
    engine = FlowEngine(input_data["flow"])
    output = engine.process_data(input_data)
    assert output == expected_output
