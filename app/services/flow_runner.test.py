import pytest

from flow_runner import flow_runner, FlowRunner

@pytest.mark.parametrize("runner,expected", [
    (FlowRunner(), 'FlowRunner instance returned'),
    (None, 'Error creating runner'),
    (123, 'Error creating runner: expected instance of FlowRunner')
])
def test_flow_runner(runnable, expected):
    result = flow_runner(runnable)
    assert result == expected
