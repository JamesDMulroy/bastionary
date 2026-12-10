from . import logging
import pytest
import numpy as np
from bastion import login_history

@pytest.mark.unit
def test_login_history():
    history = login_history.get_history()
    assert isinstance(history, dict)
    assert len(history) > 0

    # edge case: empty database
    history = login_history.get_history(dbname='empty_db')
    assert isinstance(history, dict)
    assert len(history) == 0

    # edge case: no data in database
    history = login_history.get_history(dbname='no_data_db')
    assert isinstance(history, dict)
    assert len(history) == 0
