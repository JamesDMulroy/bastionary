from typing import Dict, List

import pytest
import responses

from app.routers import deception_grid

@pytest.mark.usefixtures("test_client")
class TestDeceptionGridRouters:
    def test_get_deception_grid_status(self, test_client):
        response = test_client.get('/api/deception-grid/status')
        assert response.status_code == 200
        assert response.json == {
            "status": "OK"
        }

    def test_get_deception_grid_status_unauthed(self, test_client):
        response = test_client.get('/api/deception-grid/status')
        response_data = response.json
        assert response.status_code == 401

        if response_data['status'] == 'Unauthorized':
            assert 'auth_token' not in response_data.keys()
