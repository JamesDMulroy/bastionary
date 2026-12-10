Here is the requested artifact in Markdown format:

# Error Codes

## Error Code Namespace

* `Bastionary_INVALID_INPUT`: 
  * Description: One or more invalid input values were provided.
  * HTTP Mapping: 400 Bad Request

* `Bastionary_INVALID_CREDENTIALS`: 
  * Description: Credentials are invalid or missing.
  * HTTP Mapping: 401 Unauthorized

* `Bastionary_INVALID_SCHEME`: 
  * Description: The scheme used is invalid (e.g. HTTPS instead of HTTP).
  * HTTP Mapping: 400 Bad Request

* `Bastionary_INTERNAL_ERROR`: 
  * Description: An internal server error occurred.
  * HTTP Mapping: 500 Internal Server Error

* `Bastionary_SERVER_BUSY`: 
  * Description: The server is busy or unavailable.
  * HTTP Mapping: 503 Service Unavailable

* `Bastionary_UNAUTHORIZED`: 
  * Description: The user is not authorized to access the requested resource.
  * HTTP Mapping: 401 Unauthorized

* `Bastionary_FORBIDDEN`: 
  * Description: The requested action is forbidden.
  * HTTP Mapping: 403 Forbidden

* `Bastionary_NOT_FOUND`: 
  * Description: The requested resource or endpoint was not found.
  * HTTP Mapping: 404 Not Found

* `Bastionary_TIMEOUT`: 
  * Description: The request timed out.
  * HTTP Mapping: 408 Request Timeout

* `Bastionary_TOO_MANY_REQUESTS`: 
  * Description: The server is unable to process the request due to too many concurrent requests.
  * HTTP Mapping: 429 Too Many Requests

* `Bastionary_UNAVAILABLE`: 
  * Description: The server is currently unavailable.
  * HTTP Mapping: 503 Service Unavailable

* `Bastionary_GATEWAY_TIMEOUT`: 
  * Description: The gateway did not receive a response from the server in time.
  * HTTP Mapping: 502 Bad Gateway

* `Bastionary_PROTOCOL_ERROR`: 
  * Description: A protocol error occurred.
  * HTTP Mapping: 426 Upgrade Required

* `Bastionary_PORTAL_NOT_SUPPORTED`: 
  * Description: The request was sent to an unsupported portal.
  * HTTP Mapping: 406 Not Acceptable

* `Bastionary_INVALID_PORTAL`: 
  * Description: The portal is invalid.
  * HTTP Mapping: 408 Request Timeout

* `Bastionary_PORTAL_NOT_FOUND`: 
  * Description: The portal was not found.
  * HTTP Mapping: 404 Not Found

* `Bastionary_PORTAL_UNAVAILABLE`: 
  * Description: The portal is currently unavailable.
  * HTTP Mapping: 503 Service Unavailable

* `Bastionary_PORTAL_GATEWAY_TIMEOUT`: 
  * Description: The portal gateway did not receive a response from the server in time.
  * HTTP Mapping: 502 Bad Gateway

* `Bastionary_PORTAL_PROTOCOL_ERROR`: 
  * Description: A protocol error occurred on the portal.
  * HTTP Mapping: 426 Upgrade Required

* `Bastionary_INVALID_PORTAL_METHOD`: 
  * Description: The request method used is invalid.
  * HTTP Mapping: 405 Method Not Allowed

* `Bastionary_PORTAL_METHOD_NOT_ALLOWED`: 
  * Description: The request method is not allowed.
  * HTTP Mapping: 405 Method Not Allowed

* `Bastionary_PORTAL_NOT_ACCEPTABLE`: 
  * Description: The request was sent to an unacceptable portal.
  * HTTP Mapping: 406 Not Acceptable

* `Bastionary_INVALID_PORTAL_SCHEME`: 
  * Description: The scheme used is invalid for the portal.
  * HTTP Mapping: 400 Bad Request

* `Bastionary_PORTAL_SCHEME_ERROR`: 
  * Description: A scheme error occurred on the portal.
  * HTTP Mapping: 416 Range-Header

* `Bastionary_INVALID_PORTAL_VERSION`: 
  * Description: The portal version is invalid.
  * HTTP Mapping: 416 Range-Header

* `Bastionary_PORTAL_VERSION_NOT_SUPPORTED`: 
  * Description: The portal version is not supported.
  * HTTP Mapping: 416 Range-Header

* `Bastionary_PORTAL_INVALID_CREDENTIALS`: 
  * Description: The portal credentials are invalid or missing.
  * HTTP Mapping: 401 Unauthorized

* `Bastionary_PORTAL_NOT_FOUND_VERSION`: 
  * Description: The portal version was not found.
  * HTTP Mapping: 404 Not Found

* `Bastionary_PORTAL_INTERNAL_ERROR`: 
  * Description: An internal server error occurred on the portal.
  * HTTP Mapping: 500 Internal Server Error

* `Bastionary_PORTAL_BUSY`: 
  * Description: The portal is busy or unavailable.
  * HTTP Mapping: 503 Service Unavailable

* `Bastionary_PORTAL_TIMEOUT`: 
  * Description: The request to the portal timed out.
  * HTTP Mapping: 408 Request Timeout

* `Bastionary_PORTAL_TOO_MANY_REQUESTS`: 
  * Description: The portal is unable to process the request due to too many concurrent requests.
  * HTTP Mapping: 429 Too Many Requests

* `Bastionary_PORTAL_UPGRADE_REQUIRED`: 
  * Description: The upgrade is required.
  * HTTP Mapping: 426 Upgrade Required

* `Bastionary_PORTAL_BAD_REQUEST`: 
  * Description: The request to the portal was bad.
  * HTTP Mapping: 400 Bad Request

* `Bastionary_PORTAL_UNAVAILABLE_UPGRADE`: 
  * Description: The portal is currently unavailable due to upgrade.
  * HTTP Mapping: 426 Upgrade Required

* `Bastionary_PORTAL_UPGRADE`: 
  * Description: The upgrade is required on the portal.
  * HTTP Mapping: 426 Upgrade Required

* `Bastionary_PORTAL_GATEWAY_TIMEOUT`: 
  * Description: The portal gateway did not receive a response from the server in time.
  * HTTP Mapping: 502 Bad Gateway

* `Bastionary_PORTAL_UNAUTHORIZED_UPGRADE`: 
  * Description: The user is not authorized to upgrade the portal.
  * HTTP Mapping: 401 Unauthorized

* `Bastionary_PORTAL_FORBIDDEN_UPGRADE`: 
  * Description: The request to upgrade the portal is forbidden.
  * HTTP Mapping: 403 Forbidden

* `Bastionary_PORTAL_NOT_ALLOWED`: 
  * Description: The request to the portal is not allowed.
  * HTTP Mapping: 405 Method Not Allowed

* `Bastionary_PORTAL_NOT_SUPPORTED_UPGRADE`: 
  * Description: The upgrade to the portal is not supported.
  * HTTP Mapping: 406 Not Acceptable

* `Bastionary_PORTAL_UNAVAILABLE_UPGRADE`: 
  * Description: The portal is currently unavailable due to upgrade.
  * HTTP Mapping: 503 Service Unavailable

* `Bastionary_PORTAL_UNAVAILABLE_UPGRADE_REQUIRED`: 
  * Description: The portal is currently unavailable due to an upgrade.
  * HTTP Mapping: 503 Service Unavailable

* `Bastionary_PORTAL_INVALID_UPGRADE`: 
  * Description: The upgrade is invalid.
  * HTTP Mapping: 400 Bad Request

* `Bastionary_PORTAL_NOT_SUPPORTED_UPGRADE`: 
  * Description: The portal upgrade is not supported.
  * HTTP Mapping: 406 Not Acceptable

* `Bastionary_PORTAL_INVALID_UPGRADE_SCHEME`: 
  * Description: The scheme used is invalid for the upgrade.
  * HTTP Mapping: 400 Bad Request

* `Bastionary_PORTAL_UNSUPPORTED_UPGRADE`: 
  * Description: The portal upgrade is unsupported.
  * HTTP Mapping: 426 Upgrade Required

* `Bastionary_PORTAL_UNSUPPORTED_UPGRADE_SCHEME`: 
  * Description: The scheme used is not supported for the upgrade.
  * HTTP Mapping: 400 Bad Request
