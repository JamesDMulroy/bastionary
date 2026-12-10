**API Rate Limits**
================

### Limits

| Limit Type | Value |
|------------|--------|
| Burst Limit | 100 requests/sec |
| Burst Period | 1 second |
| Max Burst Limit | 200 requests |
| Min Burst Period | 5 seconds |

### Triggers

| Trigger |
|--------|
| `429 Too Many Requests`: The rate limit has been reached. |
| `420 Enhanced Rate Limit: Exceeded`: The rate limit has been exceeded due to the client's IP address. |

### Error Codes

| Error Code | Description |
|------------|------------|
| `429 Too Many Requests`: The rate limit has been reached. |
| `420 Enhanced Rate Limit: Exceeded`: The rate limit has been exceeded due to the client's IP address. |
| `440 No Basic Auth Provided`: Basic auth is required but not provided. |

### Recommended Client Backoff

When you encounter the `429 Too Many Requests` error, wait for at least 1 second before retrying the request.

When you encounter the `420 Enhanced Rate Limit: Exceeded` error, wait for at least 5 minutes before retrying the request.
