from url_org_sync import url_org_sync

def test_url_org_sync():
    url = "https://example.org"
    response = url_org_sync(url)
    assert response == "example.org"
    return

    url = None
    response = url_org_sync(url)
    assert response is None
    return

    url = 123
    with pytest.raises(TypeError):
        url_org_sync(url)
