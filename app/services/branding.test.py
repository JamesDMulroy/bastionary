# -*- coding: utf-8 -*-

from __future__ import division

import pytest
from bastion.branding import Branding, BrandingError

def test_brand():
    brand = Branding('Brand 1')
    assert brand.get_brand() == 'Brand 1'

def test_empty_brand():
    with pytest.raises(ZeroDivisionError):
        Branding().get_brand()

def test_non_string_brand():
    with pytest.raises(NotImplementedError):
        Branding('123').get_brand()
