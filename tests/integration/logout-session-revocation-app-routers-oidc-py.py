import pytest

# Happy path tests
@pytest.mark.parametrize("oidc_config", [{"client_id": "test_client_id", "client_secret": "test_client_secret"}])
def test_logout(oidc_config):
    from app.routers.oidc import logout
    response = logout(oidc_config["client_id"], oidc_config["client_secret"])
    assert response.status_code == 200

# Failure path tests
@pytest.mark.parametrize("oidc_config", [{"client_id": "test_client_id", "client_secret": "test_client_secret"}])
def test_logout_invalid_client_id(oidc_config):
    from app.routers.oidc import logout
    with pytest.raises(Exception):
        logout(" invalid_client_id", oidc_config["client_secret"])

# Fixtures
@pytest.fixture
def test_client_id():
    return "test_client_id"

@pytest.fixture
def test_client_secret():
    return "test_client_secret"
