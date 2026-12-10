import pytest

class TestMDRoutingView:
    def test_get_mdr_routing_status(self):
        from tests import test_app  # noqa: C4201

        client = test_app.test_client()

        response = client.get('/api/mdr-routing/status')

        assert response.status_code == 200

        assert response.json()['status'] == 'online'

    def test_mdr_routing_status_unavailable(self):
        from tests import test_app  # noqa: C4201

        client = test_app.test_client()

        response = client.get('/api/mdr-routing/status')

        assert response.status_code == 503

        with pytest.raises(Exception):
            response.json()
