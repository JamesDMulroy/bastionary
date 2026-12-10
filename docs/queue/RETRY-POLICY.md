**Retry Policy**
================

### Overview

Bastionary's retry policy is designed to handle transient failures and improve the overall reliability of our system. This document outlines the implementation of the retry policy, including exponential backoff with jitter and poison message handling.

### Exponential Backoff with Jitter

The exponential backoff strategy is used to handle transient failures. The retry policy will wait for a random duration between the calculated exponential time before retrying a failed operation.

#### Algorithm

1.  Calculate the exponential backoff time as follows:
    `backoff_time = initial_delay * (2^(attempt - 1))`
    where `attempt` is the number of failed attempts.
2.  Add a random jitter to the backoff time to avoid overwhelming the system with simultaneous retries:
    `jitter = random_delay * jitter_factor`
    where `random_delay` is a random time between 0 and `initial_delay / 2`, and `jitter_factor` is a configurable parameter.

#### Example

| Attempt | Backoff Time |
| --- | --- |
| 1 | 100ms |
| 2 | 200ms (100ms + 100ms) |
| 3 | 600ms (200ms * 2 + 100ms) |

### Max Attempts Per Error Class

The max attempts per error class is used to prevent the system from overwhelming with retries. When the max attempts is reached for an error class, the retry policy will give up and return the error to the caller.

#### Configuration

| Name | Default Value | Description |
| --- | --- | --- |
| `max_attempts` | 5 | The maximum number of attempts before giving up |

### Poison Message Handling

When a poison message is detected, the retry policy will give up and return the error to the caller immediately.

#### Configuration

| Name | Default Value | Description |
| --- | --- | --- |
| `poison_message_threshold` | 10 | The number of consecutive failures before considering a message as poison |

### Implementation

The retry policy is implemented as a separate module that can be easily swapped out or customized as needed.

```javascript
const retryPolicy = {
  maxAttempts: 5,
  initialDelay: 100,
  jitterFactor: 2,
  poisonMessageThreshold: 10
}

// Calculate the exponential backoff time
function backoffTime(attempts) {
  const backoffTime = initialDelay * (2 ** (attempts - 1));
  const jitter = backoffTime / 2 * Math.random();
  return backoffTime + jitter;
}

// Handle poison messages
function isPoisonMessage(attempts) {
  return attempts >= poisonMessageThreshold;
}

This code snippet provides a basic implementation of the retry policy and its configuration options. The `backoffTime` function calculates the exponential backoff time, and the `isPoisonMessage` function checks if a message is considered a poison message based on the number of attempts.
