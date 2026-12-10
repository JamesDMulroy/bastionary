import pytest

from app.commands.definitions import EmailTemplates

def test_templates():
    templates = EmailTemplates()
    assert templates.welcome() == {
        'subject': 'Welcome to Bastion',
        'text': 'Welcome to Bastion',
        'html': '<html>...</html>'
    }
    assert templates.password_reset() == {
        'subject': 'Password Reset',
        'text': 'Password Reset',
        'html': '<html>...</html>'
    }
    assert templates.email_verification() == {
        'subject': 'Verify Email',
        'text': 'Verify Email',
        'html': '<html>...</html>'
    }
    assert templates.mfa_setup() == {
        'subject': 'MFA Setup',
        'text': 'MFA Setup',
        'html': '<html>...</html>'
    }
    assert templates.team_invite() == {
        'subject': 'Team Invite',
        'text': 'Team Invite',
        'html': '<html>...</html>'
    }
    assert templates.license_created() == {
        'subject': 'License Created',
        'text': 'License Created',
        'html': '<html>...</html>'
    }

def test_templates_failure():
    with pytest.raises(ValueError):
        templates = EmailTemplates()
        templates.mfa_setup()
        templates.team_invite()
