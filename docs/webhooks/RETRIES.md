# RETRIES
Retries in Bastion are used to automatically retry a failed webhook call in a specified schedule. The following retry schedule is the default:

* Immediate: Retry as soon as the failure occurs
* 1m: Retry after 1 minute
* 5m: Retry after 5 minutes
* 30m: Retry after 30 minutes
* 2h: Retry after 2 hours
* 8h: Retry after 8 hours
* 24h: Retry after 24 hours

## Backoff

Bastion has a backoff policy to prevent overwhelming the system with rapid retries. The backoff policy is as follows:

* Initial backoff: 1 second
* Maximum backoff: 30 seconds
* Backoff multiplier: 2

## Dead-letter Behavior

If the webhook call fails after the maximum number of retries, it will be sent to the dead-letter queue. The dead-letter queue is a designated storage area for messages that are failing to reach their intended destination, such as an external service. This allows operators to inspect and handle the failed messages.
