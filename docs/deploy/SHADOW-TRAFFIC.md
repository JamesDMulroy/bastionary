**SHADOW-TRAFFIC.md**
================

## Request Mirroring

Shadow-traffic allows users to mirror requests sent to a target service, making it possible to test and inspect the requests without altering the original request.

### Example

To mirror requests sent to `http://example.com/api/echo`, you can use the following configuration in your `shadow-traffic.yml` file:

```yaml
services:
  - name: mirror
    type: request
    target: http://example.com/api/echo

### Request Mirroring Options

* `enabled`: Enable or disable mirroring (default: `true`)
* `prefix`: Add a prefix to the request path (e.g., `/mirrored/`)
* `headers`: Add or modify HTTP headers
* `query_string`: Modify or filter query string parameters

### Response Diffing

Shadow-traffic allows you to compare the response from the target service with the expected response. This can be done using the `response` section in your `shadow-traffic.yml` file:

```yaml
services:
  - name: response-diff
    type: response
    target: http://example.com/api/echo
    expected:
      status_code: 200
      body:
        type: json
        match:
          path: '$.data.name'
          value: 'John Doe'

### Sample-Rate

Shadow-traffic allows you to sample traffic for a specific time interval. This can be useful for load testing and monitoring. The `sample_rate` section in your `shadow-traffic.yml` file:

```yaml
services:
  - name: sample-rate
    type: sample-rate
    target: http://example.com/api/echo
    interval: 1h
    max_samples: 10

### Validation Pipeline

Shadow-traffic allows you to create a validation pipeline for your services. This can be done using the `validate` section in your `shadow-traffic.yml` file:

```yaml
services:
  - name: validation-pipeline
    type: validation-pipeline
    target: http://example.com/api/echo
    steps:
      - name: check-status-code
        type: status-code
        value: 200
      - name: check-response-header
        type: header
        key: 'Content-Type'
        value: 'application/json'
      - name: check-response-body
        type: json
        match:
          path: '$.data.name'
          value: 'John Doe'

Note: The above examples are fictional and for demonstration purposes only. You should consult the official documentation for more information on how to configure Shadow-Traffic.
