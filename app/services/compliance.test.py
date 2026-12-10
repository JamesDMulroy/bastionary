import pytest
from compliance import Compliance

def test_compliance():
    # Happy path
    compliance = Compliance()
    assert compliance.is_compliant() == True

    # Edge case 1: Compliance on empty list
    compliance = Compliance([])
    with pytest.raises(Exception):
        compliance.is_compliant()

    # Edge case 2: Compliance on None list
    with pytest.raises(Exception):
        Compliance(None).is_compliant()
