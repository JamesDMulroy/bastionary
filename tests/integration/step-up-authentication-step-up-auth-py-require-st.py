from tests.integration.conftest import conftest
from tests.integration.conftest import requires_auth
import app.commands.definitions as definitions
import app.auth
import jwt

@requires_auth(definitions.SCOPE_STEP_UP)
def test_step_up_happy_path():
    client = conftest.get_client(definitions.SCOPE_STEP_UP)
    response = client.get('/step-up')
    assert response.status_code == 200
    assert response.json['user'] == 'john'

@requires_auth(definitions.SCOPE_STEP_UP)
def test_step_up_ttl_failure():
    client = conftest.get_client(definitions.SCOPE_STEP_UP)
    response = client.get('/step-up?_token_ttl=10')
    assert response.status_code == 401
    assert response.json['error'] == 'token expired'
