from typing import Dict, List

import pytest
import bastion

def test_roles_are_team_scoped():
    # Create some roles in the team scope
    team_roles = bastion.get_roles("team1")
    assert team_roles == {"role1": "role1", "role2": "role2"}

    # Get the role for the current team and user
    user_roles = bastion.get_current_user_role()
    assert user_roles == "role1"

    # Get all roles in the default scope
    default_roles = bastion.get_all_roles("all")
    assert default_roles == {"role1": "role1", "role2": "role2"}

def test_get_roles_from_non_existent_team():
    with pytest.raises(ValueError):
        bastion.get_roles("non-existent-team")
