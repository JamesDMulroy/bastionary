from webhook_replay import WebhookReplay

# Create a WebhookReplay object with endpoints to be replayed
replay = WebhookReplay(['https://example.com/webhook1', 'https://example.com/webhook2'])

# Set the timeout to 10 seconds
replay.timeout = 10

# Define a payload to be sent to the webhooks
payload = {'key1': 'value1', 'key2': 'value2'}

# Define a custom header to be sent with the payload
header = {'Authorization': 'Bearer <token>'}

# Replay the webhooks with the payload and header
replay.replay(payload, headers=header)
