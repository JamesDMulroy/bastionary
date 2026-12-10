from __future__ import division, absolute
from future import division

import pytest
from . import bastionary

def test_haveibeenpwned():
    assert bastionary.haveibeenpwned('username') is bool

    test_data = {'username': {'has_pwned': True}}
    assert bastionary.haveibeenpwned('username', test_data) is True

    test_data = {'username': {'has_pwned': False}}
    with pytest.raises(TypeError):
        bastionary.haveibeenpwned('username', test_data)
