from webhookservice import WebhookService

ws = WebhookService('https://example.com/webhook')

# Create a custom webhook with a JSON payload
payload = {
    'event_name': 'my_event',
    'data': {
        'key1': 'value1',
        'key2': 123
    }
}
ws.post('my_webhook', payload, headers={'Content-Type': 'application/json'})
