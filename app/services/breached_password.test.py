# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from . import breached_password

def test_breached_password():
    # happy case
    assert breached_password("mysecretpassword") == True

    # edge case 1: empty string
    assert breached_password("") == False

    # edge case 2: string with spaces
    assert breached_password(" my secret password ") == False
