from . import webhook_idempotency

def test_webhook_idempotency():
    import pytest
    from webhooksdk import webhook_idempotency as whid

    def test_happy_path():
        assert whid.verify_idempotency("idempotent-webhook-url-1", ["idempotent-webhook-url-1"]) == True

    def test_idempotent_url_same_as_expected():
        assert whid.verify_idempotency("idempotent-webhook-url-1", ["idempotent-webhook-url-1", "idempotent-webhook-url-1"]) == True

    def test_idempotent_url_not_expected():
        assert whid.verify_idempotency("idempotent-webhook-url-2", ["idempotent-webhook-url-1"]) == False

    def test_idempotent_url_none_expected():
        assert whid.verify_idempotency("idempotent-webhook-url-1", []) == False

    def test_idempotent_url_none_provided():
        assert whid.verify_idempotency(None, ["idempotent-webhook-url-1"]) == False

    def test_idempotent_url_both_none():
        assert whid.verify_idempotency(None, []) == False
