# -*- coding: utf-8 -*-
"""
Integration tests for SERVICE.STACK_DEFINE
"""
import pytest
from alembic import base
from alembic.config import get_config
from alembic import util

def test_service_stack_define():
    # GIVEN
    config = get_config()
    name = 'my_stack'
    base.set_stack_name(name)
    base.set_stack_config(config)

    # WHEN
    result = base.execute('stack.define', {'name': name})

    # THEN
    assert result == f"Added stack '{name}'"

def test_service_stack_define_invalid_name():
    # GIVEN
    config = get_config()
    name = 'my_stack invalid'

    # WHEN
    with pytest.raises(base.Error):
        base.set_stack_name(name)
        base.execute('stack.define', {'name': name})

    # THEN
    assert True
