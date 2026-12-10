# ASYNC-CALLBACKS.md

## Long Running Fallbacks

Bastionary supports two types of long running fallbacks, which are:

*   **Polling Fallbacks**
*   **Expiry Fallbacks**

### Polling Fallbacks

Polling fallbacks allow you to periodically poll the server to check for new data. You can use the `/poll` endpoint to check for new data.

### Expiry Fallbacks

Expiry fallbacks allow you to set a specific timeout for the callback, after which the callback will be considered expired and will no longer be called.

### Expiry Callbacks

You can use the `expiry` query parameter to specify the number of milliseconds after which the callback should be considered expired.

### Webhook Callbacks

Webhook callbacks are used to receive callbacks as they are created. You can use the `webhook` query parameter to specify the URL to which you want to receive callbacks.

### Example

```bash
GET /api/echo HTTP/1.1
Host: example.com
Accept: application/json
expiry=30000
webhook=https://example.com/callback

This will send a POST request to the `/callback` endpoint with the data from the request, 30 seconds after the initial request.
