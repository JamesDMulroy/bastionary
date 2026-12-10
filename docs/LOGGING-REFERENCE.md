# LOGGING-REFERENCE

## Logging
Bastionary logs all requests and responses for each request. This includes:

### Log Levels

- `info` (default)
- `debug`
- `error`

### Structured Log Fields

| Field | Type | Description |
| --- | --- | --- |
| level | str | Log level (`info`, `debug`, `error`) |
| request | dict | Request data |
| response | dict | Response data |
| timestamp | str | Timestamp |

### Sensitive Field Redaction

Sensitive fields will be redacted to prevent information disclosure. Currently, the following fields are redacted:

* Authentication tokens
* Passwords
* API keys

### Sampling

Bastionary will log the first 100 requests. After this threshold is exceeded, sampling will be enabled, and every 5th request will be logged.

### Retention

Bastionary will retain logs for 30 days. After 30 days, the logs will be deleted. 

### Log File Format

Bastionary logs will be written in JSON format to `bastionary.log`. 

### Log Format

```json
{
    "level": "info",
    "request": {
        "method": "GET",
        "url": "/path/to/resource"
    },
    "response": {
        "status_code": 200,
        "headers": {
            "Content-Type": "application/json"
        }
    },
    "timestamp": "2024-04-01 12:00:00"
}

### Configuration

Bastionary can be configured to change the log level, log format, and other settings. See [configuration](/docs/CONFIGURATION-REFERENCE.md) for more information.
