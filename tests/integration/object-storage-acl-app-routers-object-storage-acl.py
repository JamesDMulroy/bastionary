import pytest

from app.routers.object_storage_acl import ObjectStorageAclRouter

class TestObjectStorageAclRouter:
    def test_success_response(self, client):
        url = '/api/object-storage-acl/status'
        response = client.get(url)
        assert response.status_code == 200
        assert response.json == {'status': 'OK'}

    def test_unauthenticated_request(self, client):
        url = '/api/object-storage-acl/status'
        response = client.get(url, headers={'Authorization': 'Bearer invalid_token'})
        assert response.status_code == 401
