from webhooks_outbound import Webhook

# Define an action on new message received with custom data processing
def handle_message(message):
    processed_data = process_custom_data(message.data)
    print('Received message:', processed_data)

# Set up the webhook with custom data processing
wh = Webhook('https://myapp.com/webhooks/endpoint')
wh.set_handler(handle_message)

# Define custom data processing function
def process_custom_data(data):
    # Custom data processing logic here
    return data

# Set up custom data processing middleware
wh.set_middleware(process_custom_data)
