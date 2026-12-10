### API Documentation
#### Webhook Setup

Webhooks are used to provide real-time updates to your API. They are used to notify your app when certain events happen in the API.

#### Signature Verification

Before a webhook can be verified, it must be signed with a secret key.

#### Webhook Signature

The signature is a base64 encoded string containing the payload and a secret key. 

#### Example

```bash
signature = "your_secret_key" + payload
signature = base64.encode(signature)

#### Verification

```bash
payload = request.get_json()
signed = base64.decode(request.headers["X-SIGN"])
if signed == signature:
    // Webhook was successfully verified

#### Replay Protection

To prevent replay attacks, we use a timestamp to ensure that the message is recent. 

#### Deduplication

We also use a unique id to prevent duplicate messages.

#### Webhook Payload

The payload of the webhook should contain the following information:

*   `id`: unique id for the message
*   `event`: the name of the event
*   `data`: the data associated with the event

#### Webhook Response

The response to the webhook should be in JSON format and contain the following information:

*   `status`: the status of the webhook (ok, error)
*   `message`: a message about the status of the webhook
