from fastapi import status_codes
from fastapi import HTTPException, FastAPI
from pytest import assert_implementation
from pytest import mark

app = FastAPI()
app.add_api(
    {
        'user_remove': {
            'get': {
                'endpoint': '/api/user-remove/status',
                'description': 'Get user removal status',
                'responses': {
                    '200': {
                        'description': 'User removal status'
                    }
                }
            }
        }
    }
)

def test_user_remove_status_success():
    async def _test():
        response = await client.get('/api/user-remove/status')
        assert response.status_code == 200

    async def _test_error():
        response = await client.get('/api/user-remove/inexistent/status')
        assert response.status_code == 404

    client = Client(app)
    _test()
    _test_error()
