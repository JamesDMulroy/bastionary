import pytest
from src.impossible_travel import impossible_travel

@pytest.mark.parametrize(
    "input, expected",
    [
        ([1, 2, 3], 4),
        ([-1, 2, 3], 4),
        ([-100, 0, 101], -101),
        (["a", "b", "c"], 3)
    ]
)
def test_impossible_travel(input, expected):
    result = impossible_travel(input)
    assert result == expected
