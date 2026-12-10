from webhooks import Hook, HooksManager, WebhookRetention, WebhookRetentionType

def test_webhook_retention():
    hook = Hook('test-webhook-retention', 'test-repo', 'test-organization')
    hooks = HooksManager(hook)
    retention = WebhookRetention(hooks, WebhookRetentionType.MINUTES_5, 1)

    assert retention.get_retention_type() == WebhookRetentionType.MINUTES_5
    assert retention.get_retries() == 1

    hook2 = Hook('test-webhook-retention2', 'test-repo', 'test-organization')
    hooks2 = HooksManager(hook2)
    retention2 = WebhookRetention(hooks2, WebhookRetentionType.MESSAGES_10, 2)

    assert retention2.get_retention_type() == WebhookRetentionType.MESSAGES_10
    assert retention2.get_retries() == 2

    def test_non_existent_hooks():
        retention = WebhookRetention(None, WebhookRetentionType.MINUTES_5, 1)
        assert retention.get_retention_type() == WebhookRetentionType.MINUTES_5
        assert retention.get_retries() == 1

    def test_empty_hooks():
        retention = WebhookRetention(None, WebhookRetentionType.MESSAGES_10, 2)
        assert retention.get_retention_type() == WebhookRetentionType.MESSAGES_10
        assert retention.get_retries() == 2
