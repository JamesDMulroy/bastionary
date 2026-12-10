from __future__ import absolute_import
from astropy.utils import webhooks_outbound

def test_webhooks_outbound():
    def test_happy_path():
        response = webhooks_outbound.WebhooksOutbound("example.com")
        assert response.status_code == 200
        assert response.text == '{"status": "success"}'

    def test_empty_url():
        with pytest.raises(webhooks_outbound.WebhooksError):
            webhooks_outbound.WebhooksOutbound("")

    def test_invalid_url():
        with pytest.raises(webhooks_outbound.WebhooksError):
            webhooks_outbound.WebhooksOutbound("http://example.com:80")
