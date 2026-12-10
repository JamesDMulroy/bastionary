import pytest
import os
from bastion import commands, utils

@pytest.mark.unit
def test_invite_user_success():
    user1 = utils.create_user('user1@example.com')
    user2 = utils.create_user('user2@example.com')
    invite = commands.InviteUserCommand(user1.email, 'user-role')
    assert invite.execute() == 'Invitation sent to user2'

@pytest.mark.unit
def test_invite_user_failure():
    user1 = utils.create_user('user1@example.com')
    with pytest.raises(commands.CommandError):
        invite = commands.InviteUserCommand('invalid_email')
        assert invite.execute() == 'Error: invalid_email not found'
