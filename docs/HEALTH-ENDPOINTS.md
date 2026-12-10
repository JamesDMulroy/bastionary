# Health Endpoints

## Overview

These endpoints are used to verify the health of the service. They return simple HTTP responses.

### /health

* **Method:** GET
* **Endpoint:** /health
* **Expected Response Shape:** 200 OK

### /readyz

* **Method:** GET
* **Endpoint:** /ready
* **Expected Response Shape:** 200 OK

### /livez

* **Method:** GET
* **Endpoint:** /live
* **Expected Response Shape:** 200 OK

### /metrics

* **Method:** GET
* **Endpoint:** /metrics
* **Expected Response Shape:** 200 OK
```json
{
  "status": "ok"
}

Note: These endpoints do not return any additional information. They simply verify that the service is running correctly.
Note: For the /metrics endpoint, the response body is empty.
