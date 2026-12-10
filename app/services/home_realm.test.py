from __future__ import print_function
import pytest
from bastion import home_realm

@pytest.mark.parametrize("args, expected", [
    ("", "None"),
    ({"name": "John", "realm": "earth"}, "earth"),
    ({"name": "Jane", "realm": "mars"}, "mars"),
])
def test_home_realm(args, expected):
    assert home_realm(**args) == expected

def test_home_realm_edge():
    with pytest.raises(ZeroDivisionError):
        home_realm()
