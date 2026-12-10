from __future__ import absolute_import
from __future__ import division
from __future__ import print_function
import os
import subprocess

def test_roll_forward_and_restart():
    # given
    pin1 = 12345
    pin2 = 67890

    # when
    from app.commands.definitions import SERVICE

    # then
    SERVICE.ROLLBACK = pin1
    SERVICE.ROLLBACK = pin2

    # assert
    assert SERVICE.ROLLBACK == pin2

def test_rollback_to_invalid_pin_fails():
    # given
    pin1 = 12345
    pin2 = 'invalid'

    # when
    from app.commands.definitions import SERVICE

    # then
    SERVICE.ROLLBACK = pin1
    SERVICE.ROLLBACK = pin2

    # assert
    try:
        SERVICE.ROLLBACK = pin2  # this should fail
    except Exception as exc:
        assert isinstance(exc, TypeError)
