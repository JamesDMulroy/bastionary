# Error Response Patterns for COOKBOOK-ERROR

The following patterns can be used to return error responses from the API for COOKBOOK-ERROR.

### Patterns

### 400 Bad Request

* `HTTP Status Code: 400`
* `JSON Body:_
  ```
  {
    "type": "Bad Request",
    "code": "BAD_REQUEST",
    "message": "Your request was invalid. Please check the parameters."
  }
  ```
  * `Retry After: No`

### 422 Unprocessable Entity

* `HTTP Status Code: 422`
* `JSON Body:_
  ```
  {
    "type": "Unprocessable Entity",
    "code": "UNPROCESSABLE_ENTITY",
    "message": "Your request was unprocessable. Please check the parameters."
  }
  ```
  * `Retry After: No`

### 429 Too Many Requests

* `HTTP Status Code: 429`
* `JSON Body:_
  ```
  {
    "type": "Too Many Requests",
    "code": "TOO_MANY_REQUESTS",
    "message": "You have made too many requests. Please try again later."
  }
  ```
  * `Retry After: 30 seconds`

### 500 Internal Server Error

* `HTTP Status Code: 500`
* `JSON Body:_
  ```
  {
    "type": "Internal Server Error",
    "code": "INTERNAL_SERVER_ERROR",
    "message": "A server error occurred. Please try again later."
  }
  ```
  * `Retry After: No`

### 503 Service Unavailable

* `HTTP Status Code: 503`
* `JSON Body:_
  ```
  {
    "type": "Service Unavailable",
    "code": "SERVICE_UNAVAILABLE",
    "message": "The service is currently unavailable. Please try again later."
  }
  ```
  * `Retry After: 30 seconds`

### 503 Service Unavailable with Reason

* `HTTP Status Code: 503`
* `JSON Body:`
  ```
  {
    "type": "Service Unavailable",
    "code": "SERVICE_UNAVAILABLE",
    "message": "The service is currently unavailable. Please try again later.",
    "reason": "Maintenance"
  }
  ```
  * `Retry After: 30 seconds`
  * `Reason`: "Maintenance"
