# Headers Spec

## Required Headers

The following headers are required for every request and response.

### Common

| Header | Description | Location |
| --- | --- | --- |
| `Host` | Hostname or IP address | Request/Response |
| `User-Agent` | User-Agent identifier | Request |
| `Accept` | Acceptable content type | Request |
| `Content-Type` | Request content type | Request |

## Optional Headers

The following headers are optional and may be used for additional functionality.

### Request

| Header | Description | Location |
| --- | --- | --- |
| `Authorization` | Authentication credentials | Request |
| `Content-Length` | Request body length | Request |

### Response

| Header | Description | Location |
| --- | --- | --- |
| `Content-Length` | Response body length | Response |

### Custom X-headers

| Header | Description | Location |
| --- | --- | --- |
| `X-Custom-Header` | Custom header for additional functionality | Request/Response |

### Deprecation

| Header | Description | Location |
| --- | --- | --- |
| `X-Deprecated-Header` | Deprecated header for legacy support | Request/Response |

### Example

* `Request:` `Host: example.com` `User-Agent: MyUserAgent` `Accept: application/json` `Authorization: Bearer token`
* `Response:` `Content-Type: application/json` `Content-Length: 123` `X-Custom-Header: CustomValue`
