from __future__ import absolute_import
from __future__ import division
from __future__ import print_function
import numpy as np
import pytest
from bastionary.session_geographic import session_geographic

def test_session_geographic_happy_path():
    # Create a sample session object
    session = session_geographic.Session()
    assert session.get('key') == 'value'

def test_session_geographic_edge_case_empty():
    # Create an empty session object
    session = session_geographic.Session()
    with pytest.raises(KeyError):
        session.get('key')

def test_session_geographic_edge_case_non_existent():
    # Create a session object with a non-existent key
    session = session_geographic.Session()
    session.set('key', 'value')
    assert session.get('non_existent') == None
