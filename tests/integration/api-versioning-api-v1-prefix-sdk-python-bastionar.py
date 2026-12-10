from pytest import main, skip

# happy path test
def test_api_versioning():
    import requests
    from sdk.python.bastionary.client import BastionaryClient

    client = BastionaryClient()

    response = client.get('/api/versions')

    assert response.status_code == 200
    assert response.json()['apiVersion'] == '1'

# failure path test
@skip
def test_api_versioning_no_prefix():
    import requests
    from sdk.python.bastionary.client import BastionaryClient

    client = BastionaryClient('/api/v2')

    response = client.get('/api/versions')

    assert response.status_code == 200
    assert response.json()['apiVersion'] == '2'
