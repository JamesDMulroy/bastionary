# ERROR-ENVELOPE
### JSON Shape

This section defines the structure of the JSON object returned when an error occurs.

### Shape
```json
{
  "code": <number>,
  "message": <string>,
  "details": <string>,
  "request_id": <string>
}

### Fields

| Field | Description |
| --- | --- |
| code | The error code returned from the server. |
| message | The human-readable error message. |
| details | Additional details about the error. |
| request_id | The ID of the original request that triggered this error. |
