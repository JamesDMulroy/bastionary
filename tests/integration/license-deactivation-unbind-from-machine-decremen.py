import pytest
from app.commands import LICENSE_DEACTIVATE

def test_license_deactivate(happy_base):
    happy_base.license.deactivate()
    assert happy_base.license.is_activated() == False
    assert happy_base.license.activated_count == 0

def test_license_deactivate_invalid(happy_base):
    with pytest.raises(Exception):
        happy_base.license.deactivate()
        assert happy_base.license.is_activated() == False
        assert happy_base.license.activated_count == 0
