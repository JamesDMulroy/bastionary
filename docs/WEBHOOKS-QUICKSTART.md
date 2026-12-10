# Webhooks in Bastionary

Webhooks are a powerful tool for real-time communication between two services. They allow services to notify each other of events in a way that is flexible and scalable.

## Registering an Endpoint

To register a webhook in Bastionary, you need to create an endpoint that accepts POST requests. The endpoint should be able to receive the JSON payload that is sent from the source service.

For example:
```bash
curl -X POST -H "Content-Type: application/json" -d '{
  "name": "My Webhook",
  "url": "https://example.com/webhook-endpoint"
}' http://localhost:3000/webhooks
## Verifying Signatures

To verify the signature of the webhook, you need to use a secret key that is shared between the source service and the endpoint.

For example:
```bash
const express = require('express');
const app = express();
const body = req.body;
const secret = 'my_secret_key';
const signature = req.headers['x-signature'];
if (body.secret === signature) {
  // Handle the event
} else {
  // Return an error
}
## Handling Events

Webhooks can be used to handle various events. In this example, we will use the `handleEvent` function to process the received event:
```javascript
const event = {
  name: req.body.name,
  data: req.body.data
};
// Process the event
const result = await handleEvent(event);
// Return a response to the source service
res.json({ success: true });
## Retry and Idempotency

Webhooks can be configured to retry failed events. This is useful when the endpoint is not able to process the event immediately. The `retryCount` and `idempotent` options can be used to configure the retry behavior:
```javascript
const retryCount = 5;
const idempotent = true;
## Local Development

When developing a service that sends webhooks, you can use `ngrok` to simulate the endpoint in a local environment.

```bash
npx ngrok http 3000 -subdomain bastionary-webhook
This will start the service and provide a `https://` URL that can be used by the source service to send webhooks.

## API Documentation

The following is an example API documentation for the webhook endpoint:
# Webhook API

### POST /webhooks

* `name`: String
* `url`: String
* `data`: Object
* `retryCount`: Number
* `idempotent`: Boolean

### Response

* `success`: Boolean

### Errors

* `400`: Validation Error
* `401`: Unauthorized
* `503`: Service Unavailable
