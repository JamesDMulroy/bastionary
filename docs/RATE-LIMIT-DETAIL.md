# RATE-LIMITING
### Introduction

This document outlines the process for implementing rate limiting for the application Bastionary. We'll cover the basics of rate limiting, including burst vs sustained limits, headers returned, scope, and recovery.

### Rate Limiting Overview

Rate limiting is a technique used to limit the number of requests a user can make to a resource within a certain time period. This can help prevent abuse and denial-of-service (DoS) attacks.

### Burst vs Sustained Limits

*   **Burst Limit**: The maximum number of requests that can be made within a short time period (typically 1-5 minutes).
*   **Sustained Limit**: The maximum number of requests that can be made within a longer time period (typically 1-24 hours).

### Headers Returned

When a request is rate-limited, the following headers will be returned:

| Header | Description |
| --- | --- |
| `X-RateLimit-Limit` | The sustained rate limit for the user |
| `X-RateLimit-Remaining` | The remaining requests allowed for the sustained rate limit |
| `X-RateLimit-Burst` | The burst rate limit for the user |
| `X-RateLimit-Remaining-Burst` | The remaining requests allowed for the burst rate limit |
| `Retry-After` | The timestamp at which the user may make their next request |
| `X-RateLimit-Reset` | The timestamp at which the rate limit will reset |

### Scope

*   **Global**: The rate limit applies to all users.
*   **User**: The rate limit applies to a specific user.
*   **IP**: The rate limit applies to a specific IP address.

### Recovery Formula

When a user exceeds the rate limit, the following formula is used to calculate the time until they can make their next request:

`time_until_next_request = (time_to_reset - current_time) + 1.001`

This formula takes into account the time it takes for the rate limit to reset and adds 1ms to ensure that the user cannot immediately make another request.
