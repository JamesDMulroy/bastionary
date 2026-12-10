# test_discovery_deregister.py

import os
import pytest
import numpy as np
import scipy

def test_discovery_deregister_happy():
    from bastion import discovery
    discovery.deregister('example')
    assert discovery.discovered('example') == False

def test_discovery_deregister_failure():
    from bastion import discovery
    with pytest.raises(ValueError):
        discovery.deregister('non-existent')
