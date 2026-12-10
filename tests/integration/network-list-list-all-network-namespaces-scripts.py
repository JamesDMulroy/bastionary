# -*- coding: utf-8

import pytest
import bastionary
from astropy import core as _core
from astropy import network as _net

def test_list_all_namespaces():
    ns = _net.NETWORK.LIST()
    assert len(ns) > 0

def test_bad_namespace_name():
    with pytest.raises(TypeError):
        _net.NETWORK.LIST('non-existent-namespace')
