# BUDGET-AWARE-RETRIES.md

## Overview

This document describes the implementation of a token-bucket algorithm to manage retries in our system. The purpose of this algorithm is to prevent retry storms when making requests to external APIs.

## Motivation

We have seen instances where the application makes multiple requests to an external API in rapid succession, leading to an overload on the API's side. This can result in the API rejecting our requests and even blacklisting our IP. To prevent this from happening, we need to implement a mechanism to limit the number of requests we make to the external API.

## Algorithm

The token-bucket algorithm is a simple yet effective way to limit the number of requests made to the external API. Here's a brief overview of how it works:

*   We maintain a bucket that contains a certain number of tokens. Each token represents a single request that can be made to the external API.
*   When a request is made to the external API, we check if there are tokens available in the bucket. If there are, we remove one token from the bucket and make the request.
*   If there are no tokens available, we do not make the request and schedule it for a later time when tokens are available.
*   We also need to consider the case where the external API returns an error, in which case we should retry the request after a certain amount of time.

## Implementation

We will implement the token-bucket algorithm using a simple data structure and a few functions to manage the tokens. Here's a high-level overview of the implementation:

*   We will use a `TokenBucket` struct to store the number of tokens and the rate at which they are added or removed.
*   We will use a `RequestScheduler` struct to manage the scheduling of requests to be made when tokens are available.
*   We will use a `retryPolicy` struct to define the rate at which tokens are added or removed and the maximum number of retries to be made.
*   We will use a `clock` package to manage time and scheduling.

Here's an example of how the `TokenBucket` struct can be implemented in Go:
```go
type TokenBucket struct {
    tokens     int
    capacity   int
    rate       float64
    addedAt    time.Time
}

func (b *TokenBucket) AddTokens() {
    time := now()
    if time.Since(b.addedAt).Minutes() > b.rate {
        b.tokens = b.capacity
        b.addedAt = time
    } else {
        b.tokens = int(b.capacity * time.Since(b.addedAt).Minutes().Seconds())
    }
}

func (b *TokenBucket) RemoveTokens(n int) bool {
    if b.tokens >= n {
        b.tokens -= n
        return true
    }
    return false
}
And here's an example of how the `RequestScheduler` struct can be implemented:
```go
type RequestScheduler struct {
    tokenBucket *TokenBucket
    queue       []Request
}

func (s *RequestScheduler) ScheduleRequest(r Request) {
    if s.tokenBucket.RemoveTokens(1) {
        // Make the request
        // ...
        s.queue = append(s.queue, r)
    } else {
        // Add the request to the queue
        s.queue = append(s.queue, r)
    }
}

func (s *RequestScheduler) ProcessQueue() {
    for _, req := range s.queue {
        // Make the request
        // ...
        s.queue = s.queue[:len(s.queue)-1]
    }
}
And here's an example of how the `retryPolicy` struct can be implemented:
```go
type RetryPolicy struct {
    maxRetries int
    minSleep   time.Duration
}

func (p *RetryPolicy) GetNextRetryTime() time.Time {
    return time.Now().Add(p.minSleep)
}
## Configuration and Tuning

The token-bucket algorithm and its implementation can be configured and tuned to suit our system's needs. Here are some parameters that can be adjusted:

*   `capacity`: The maximum number of tokens in the bucket.
*   `rate`: The rate at which tokens are added to the bucket.
*   `maxRetries`: The maximum number of retries to be made.
*   `minSleep`: The minimum amount of time to wait before retrying a request.

## Conclusion

The token-bucket algorithm is a simple yet effective way to prevent retry storms when making requests to external APIs. By limiting the number of requests made to the external API, we can reduce the likelihood of overload and errors. By implementing a retry policy, we can also reduce the number of errors and improve the overall reliability of our system.
