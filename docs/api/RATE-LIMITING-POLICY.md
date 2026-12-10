# Rate Limiting Policy

## Overview

This document outlines the rate limiting policy for the Bastionary API, which is used to control and manage API requests from clients to prevent abuse and maintain the health of the service.

## Token Bucket vs Leaky Bucket

The API uses a token bucket to implement rate limiting. The token bucket is an algorithmic approach that allows a certain number of tokens to be added to a bucket at a certain rate. When a request is made, a token is removed from the bucket. When the bucket is empty, no further requests are made until enough tokens have been added to allow another request.

### Token Bucket Algorithm

1.  **Token addition**: Tokens are added to the bucket at a fixed rate (`tokensPerSecond`).
2.  **Token removal**: When a request is made, a token is removed from the bucket.
3.  **Bucket size**: The bucket has a fixed size (`bucketSize`).
4.  **Token expiration**: When a token is removed from the bucket, the token is not replaced until the next token addition.

### Leaky Bucket Algorithm

The leaky bucket is another algorithmic approach to rate limiting. The main difference with the token bucket is that the leaky bucket does not replace removed tokens. When a request is made, the bucket leaks and the time until the next request is made is proportional to the current number of tokens in the bucket.

### Rate Limiting Configuration

To configure the rate limiting policy, the following parameters must be defined:

*   `tokensPerSecond`: The number of tokens added to the bucket per second.
*   `bucketSize`: The size of the bucket.
*   `leakyBucketDrainTime`: The time it takes for the leaky bucket to drain (in seconds).
*   `maxAllowedRequests`: The maximum number of requests allowed per second.

### Per-Tenant/Per-Route Limits

To implement per-tenant or per-route limits, a separate bucket can be maintained for each tenant or route. This allows for independent rate limiting for each tenant or route.

### Rate Limiting Strategies

The following rate limiting strategies can be implemented:

*   Fixed Window: A fixed time window is used to count requests.
*   Sliding Window: A sliding time window is used to count requests.
*   Moving Average: The average number of requests over a fixed time period is used to determine the rate.
*   Average Time: The average time between requests is used to determine the rate.

### Rate Limiting Enforcement

Rate limiting is enforced by checking the number of tokens available in the bucket before allowing a request. If the number of tokens is less than or equal to 0, the request is blocked.

### Logging and Analytics

Logs are generated for rate limiting events, including:

*   Rate limiting hits
*   Rate limiting misses
*   Exceeded rate limits

Logs are available for analysis and monitoring in the API logs.

### API Gateway Configuration

To configure the rate limiting policy in the API gateway, the following settings must be defined:

*   `enabled`: Whether rate limiting is enabled or disabled.
*   `rateLimitingPolicy`: The rate limiting policy to use (token bucket or leaky bucket).
*   `rateLimitingConfig`: The configuration for the rate limiting policy (tokensPerSecond, bucketSize, leakyBucketDrainTime, maxAllowedRequests).

Example configuration for the token bucket policy:

```yml
enabled: true
rateLimitingPolicy: token-bucket
rateLimitingConfig:
  tokensPerSecond: 5
  bucketSize: 10
  maxAllowedRequests: 100

Example configuration for the leaky bucket policy:

```yml
enabled: true
rateLimitingPolicy: leaky-bucket
rateLimitingConfig:
  leakyBucketDrainTime: 1
  maxAllowedRequests: 100

### API Gateway Rate Limiting Policy

The API gateway will use the defined rate limiting policy and configuration to enforce rate limits on incoming requests. If the number of tokens is less than or equal to 0, the request is blocked. If the number of tokens is greater than 0, a token is removed from the bucket and the request is allowed. If the bucket is empty and a request is made, the bucket is refilled with tokens at the defined rate. If the bucket is full and a request is made, no tokens are removed and the request is blocked.

### Tenant Rate Limiting Policy

To apply per-tenant rate limiting, a separate bucket is used for each tenant. The rate limiting configuration is defined for each tenant. For example:

```yml
tenants:
  - id: "tenant-1"
    enabled: true
    rateLimitingPolicy: token-bucket
    rateLimitingConfig:
      tokensPerSecond: 10
      bucketSize: 20
  - id: "tenant-2"
    enabled: true
    rateLimitingPolicy: leaky-bucket
    rateLimitingConfig:
      leakyBucketDrainTime: 2
      maxAllowedRequests: 200

### Route Rate Limiting Policy

To apply per-route rate limiting, a separate bucket is used for each route. The rate limiting configuration is defined for each route. For example:

```yml
routes:
  - id: "route-1"
    enabled: true
    rateLimitingPolicy: token-bucket
    rateLimitingConfig:
      tokensPerSecond: 5
      bucketSize: 30
  - id: "route-2"
    enabled: true
    rateLimitingPolicy: leaky-bucket
    rateLimitingConfig:
      leakyBucketDrainTime: 1
      maxAllowedRequests: 100
