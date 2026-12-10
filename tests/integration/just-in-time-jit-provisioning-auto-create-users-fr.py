import pytest
from pathlib import Path
from testsuite import integration

def test_provision_user_success(integration_test):
    user = integration.create_user(
        name="jim",
        email="jim@example.com",
        auth_type="saml",
        auth_config=fixture_saml_config(),
    )
    assert user.auth_type == "saml"
    assert user.id == "jim@example.com"
    assert user.name == "jim"
    assert user.is_authenticated

def test_provision_user_fail_missing_config(integration_test):
    with pytest.raises(integration.Error):
        integration.create_user(
            name="jim",
            email="jim@example.com",
            auth_type="saml",
            auth_config=None,
        )
