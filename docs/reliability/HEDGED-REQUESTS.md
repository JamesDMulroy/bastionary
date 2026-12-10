# HEDGED-REQUESTS

## Overview

HEDGED-REQUESTS is a high-performance, low-latency request library for Node.js. It's designed to be used in production environments where low latency is crucial.

## Features

*   **Automatic retrying**: HEDGED-REQUESTS automatically retries failed requests with exponential backoff, ensuring that your application stays online even in the face of temporary failures.
*   **Hedged requests**: HEDGED-REQUESTS allows you to hedge requests, making it possible to continue executing other requests while waiting for a potentially failing request to complete.
*   **Low latency**: By automatically retrying failed requests, HEDGED-REQUESTS minimizes the impact on your application's latency.
*   **Cost vs latency trade-off**: HEDGED-REQUESTS provides fine-grained control over the trade-off between cost and latency, allowing you to optimize for your specific use case.

## API

### Request Options

| Option | Description | Default |
| --- | --- | --- |
| `maxRetries` | Maximum number of retries before giving up | 3 |
| `retriesOnFailure` | Function to call on failure | () => { return { ok: true }; } |
| `retriesExponential` | Exponential backoff strategy | true |
| `retriesFactor` | Factor to apply to exponential backoff | 1.1 |
| `retriesDelay` | Minimum delay between retries | 100ms |

### Request Methods

| Method | Description |
| --- | --- |
| `hedgeRequest` | Make a request with hedging enabled |
| `request` | Make a request without hedging enabled |

### Examples

```javascript
import { hedgeRequest } from 'hedge-requests';

// Simple request with hedging enabled
hedgeRequest('GET', 'https://example.com/api/data')
  .send()
  .then((data) => {
    console.log(data);
  })
  .catch((err) => {
    console.error(err);
  });

// Request with hedging disabled
request('GET', 'https://example.com/api/data')
  .send()
  .then((data) => {
    console.log(data);
  })
  .catch((err) => {
    console.error(err);
  });

### Applicable Read Paths

| Path | Description |
| --- | --- |
| `docs/reliability/HEDGED-REQUESTS.md` | HEDGED-REQUESTS documentation |
| `docs/usage/HEDGED-REQUESTS.md` | HEDGED-REQUESTS usage examples |
| `docs/advanced/HEDGED-REQUESTS.md` | Advanced HEDGED-REQUESTS usage |

### Cost vs Latency Trade-off

| Factor | Description |
| --- | --- |
| `retriesFactor` | Factor to apply to exponential backoff |
| `retriesDelay` | Minimum delay between retries |

### Cancel

| Method | Description |
| --- | --- |
| `cancel` | Cancel a pending request |

### Examples

```javascript
import { hedgeRequest } from 'hedge-requests';

// Simple request with hedging enabled
const request = hedgeRequest('GET', 'https://example.com/api/data');
request.cancel();
