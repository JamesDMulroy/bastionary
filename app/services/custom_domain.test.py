from __future__ import absolute_import, division, print_function, unicode_literals
from typing import List
from custom_domain import CustomDomain

def test_custom_domain():
    cd = CustomDomain()
    assert cd.get_domain() is not None

    cd.set_domain("custom")
    assert cd.get_domain() == "custom"

    cd.set_domain(None)
    assert cd.get_domain() is None
