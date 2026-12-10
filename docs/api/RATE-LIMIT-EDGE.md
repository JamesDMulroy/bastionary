# Rate Limiting on the Edge
=========================

Overview
--------

This document outlines the edge cases for rate limiting as implemented in Bastionary.

### Burst Limit

*   **Burst Limit**: The maximum number of requests that can be made to the API in a short window of time (`burst_window`).
*   **Burst Limit Exceeded**: When the burst limit is exceeded, the API will return an error code indicating that the limit has been reached.
*   **Burst Limit Reset**: The burst limit resets after the `burst_window` has passed.

### Sustained Limit

*   **Sustained Limit**: The maximum number of requests that can be made to the API over a longer window of time (`sustained_window`).
*   **Sustained Limit Exceeded**: When the sustained limit is exceeded, the API will return an error code indicating that the limit has been reached.
*   **Sustained Limit Reset**: The sustained limit resets after the `sustained_window` has passed.

### Multi-Account Abuse

*   **Multi-Account Abuse Detection**: The API will detect when multiple accounts are making a large number of requests in a short window of time.
*   **Multi-Account Abuse Prevention**: The API will prevent requests from additional accounts from being made until the abuse has subsided.

### Retry Storm

*   **Retry Storm Detection**: The API will detect when a large number of requests are being made to the API from the same IP address or account.
*   **Retry Storm Prevention**: The API will prevent requests from the offending IP address or account until the storm has subsided.

### Error Codes

| Code | Description |
| --- | --- |
| `rate-limit-burst-exceeded` | The burst limit has been exceeded. |
| `rate-limit-sustained-exceeded` | The sustained limit has been exceeded. |
| `multi-account-abuse` | The API has detected multi-account abuse. |
| `retry-storm` | A retry storm has been detected. |

### Configuration

The following configuration options are available:

*   `burst_window`: The time window for the burst limit (in milliseconds).
*   `burst_limit`: The maximum number of requests that can be made in the burst window.
*   `sustained_window`: The time window for the sustained limit (in milliseconds).
*   `sustained_limit`: The maximum number of requests that can be made in the sustained window.
*   `max_retries`: The maximum number of retries that can be made before the retry storm prevention kicks in.
*   `retry_window`: The time window for the retry storm prevention (in milliseconds).
*   `abuse_threshold`: The number of accounts that can be making requests in the abuse detection window before it is considered abuse.
*   `abuse_window`: The time window for the multi-account abuse detection (in milliseconds).

Note: These configuration options can be adjusted in the `config.json` file.
