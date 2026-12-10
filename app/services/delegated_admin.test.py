# -*- coding: utf-8 -*-

from __future__ import division

import pytest
import bastion.delegated_admin

@pytest.mark.parametrize("delegated_admin, name, description, expected", [
    (1, 'admin_1', 'admin_1 description', True),
    (0, 'admin_0', 'admin_0 description', False),
    ('invalid_type', 'invalid_admin', 'invalid_admin description', False),
])
def test_delegated_admin(delegated_admin, name, description, expected):
    assert delegated_admin.is_valid(name, description) == expected
