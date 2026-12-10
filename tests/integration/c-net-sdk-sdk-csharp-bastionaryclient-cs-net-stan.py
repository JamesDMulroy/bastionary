import pytest

def test_get_bastionary_client_success():
    import sdk.csharp
    client = sdk.csharp.BastionaryClient()
    resp = client.Get("https://example.com")
    assert resp.IsSuccess is True

def test_get_bastionary_client_failure():
    import sdk.csharp
    client = sdk.csharp.BastionaryClient()
    with pytest.raises(Exception):
        client.Get("https://example.com/404")
