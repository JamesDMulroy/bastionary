from webhooks import WebhookRetainer

def process_webhook_response(response):
    if response.status_code == 200:
        print('Success!')
    else:
        print('Error')

# Create a web hook retainer with retries enabled and custom response handler
retainer = WebhookRetainer(
    url='https://example.com/webhook/endpoint',
    payload={'key': 'value', 'another_key': 'another_value'},
    retries=5,
    response_handler=process_webhook_response
)

# Call the retainer with a payload and print the result
retainer.send(payload={'key': 'new_value'})
