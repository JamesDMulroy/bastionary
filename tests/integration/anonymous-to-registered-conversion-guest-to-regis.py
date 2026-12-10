#!/usr/bin/env python
# -*- coding: us-ascii -*-
# test_guest_to_registered_scaffold.py

import pytest

def test_guest_to_registered_scaffold(happy_guest_user):
    router = happy_guest_user['router']
    guest_to_registered = router.get_guest_to_registered_scaffold()
    assert guest_to_registered is not None

def test_guest_to_registered_scaffold_failure_guest_already_registered():
    router = {'guest_to_registered': None}
    with pytest.raises(Exception):
        router.get_guest_to_registered_scaffold()
