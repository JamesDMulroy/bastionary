from typing import Tuple

import pytest
import numpy as np

from app import definitions, utils, commands

def test_get_profile():
    profile = definitions.Profile(
        name="Test Profile",
        email="test@example.com",
        description="A test profile"
    )
    resp = commands.get_profile(profile.id)
    assert resp == profile

def test_get_profile_not_found():
    with pytest.raises(commands.ProfileNotFound):
        resp = commands.get_profile(0)
        assert False == resp
