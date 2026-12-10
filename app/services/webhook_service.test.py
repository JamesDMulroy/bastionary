from webhooks import webhook_service

class TestWebhookService:
    def test_webhooks_service_sends_messages_when_called(self):
        self.mock = MagicMock()
        result = webhook_service.webhook_service(self.mock)
        assert result == {"sent": True}
        self.mock.assert_called()
    
    def test_webhooks_service_raises_error_if_unsupported_message(self):
        self.mock = MagicMock()
        with self.assertRaises(webhook_service.UnsupportedMessageError):
            webhook_service.webhook_service(self.mock, "Unsupported message")
    
    def test_webhook_service_raises_error_if_unsupported_status(self):
        self.mock = MagicMock()
        with self.assertRaises(webhook_service.UnsupportedStatusError):
            webhook_service.webhook_service(self.mock, 202, "OK")
