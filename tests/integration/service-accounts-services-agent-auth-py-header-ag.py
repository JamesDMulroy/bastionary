import pytest

# tests/integration/agent_auth.py

from app.routers.agent_auth import AgentAuthService

@pytest.mark.parametrize("auth_service, auth_service_id, agent_id, agent_name, token_type, token_data, expected_result, expected_message", [
    # happy path
    ("Agent Auth Service", 1, "12345", "MyAgent", "JWT", {"token": "my_token"}, 201, "Agent created"),
    # failure path
    ("Invalid auth service id", 0, "12345", "MyAgent", "JWT", {"token": "my_token"}, 422, "Invalid auth service id"),
])

def test_agent_auth_service(auth_service, auth_service_id, agent_id, agent_name, token_type, token_data, expected_result, expected_message):
    response = AgentAuthService().create_agent(auth_service, auth_service_id, agent_id, agent_name, token_type, token_data)
    assert response.status_code == expected_result
    assert response.json["message"] == expected_message
