from webhook_dispatch import Webhook

webhooks = [
    Webhook('http://example.com/api/endpoint1'),
    Webhook('http://example.com/api/endpoint2?param=value')
]

responses = webhooks.post(
    url='https://example.com/api/endpoint1',
    headers={'Authorization': 'Bearer token'},
    data={'key': 'value'},
    params={'foo': 'bar'}
)
for response in responses:
    print(response.text)
