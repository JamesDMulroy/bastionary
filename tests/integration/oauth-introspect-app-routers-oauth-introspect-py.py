from fastapi import HTTP
from fastapi import status
from fastapi.test import assert_response, assert_server_error

async def test_oauth_introspect_status():
    async with openapi_test_client() as client:
        response = await client.get('/api/oauth-introspect/status')
        assert response.status_code == status.HTTP_200_OK

async def test_oauth_introspect_status_no_authz_token():
    async with openapi_test_client() as client:
        response = await client.get('/api/oauth-introspect/status', headers={'Authorization': None})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
