# Rate Tier Detail

## Rate Tiers and Limits

Bastionary uses a combination of rate tiers and limits to manage the number of API requests an application can make within a given time window. The following document describes the different rate tiers and limits that are applicable to all API calls within Bastionary.

### Overview

Bastionary uses a tiered approach to manage rate limits, with each tier having its own set of limits and constraints. The tier system is designed to ensure that no single application can monopolize the API and impact other users.

### Rate Tiers

#### Tier 1: Basic

| Tier | Burst Capacity | Soft Cap | Hard Cap |
| --- | --- | --- | --- |
| 1  | 100 requests per minute | 500 requests per hour | 1000 requests per day |

*   100 requests per minute burst capacity
*   500 requests per hour soft cap
*   1000 requests per day hard cap

#### Tier 2: Standard

| Tier | Burst Capacity | Soft Cap | Hard Cap |
| --- | --- | --- | --- |
| 2  | 200 requests per minute | 1000 requests per hour | 5000 requests per day |

*   200 requests per minute burst capacity
*   1000 requests per hour soft cap
*   5000 requests per day hard cap

#### Tier 3: Premium

| Tier | Burst Capacity | Soft Cap | Hard Cap |
| --- | --- | --- | --- |
| 3  | 500 requests per minute | 5000 requests per hour | 25000 requests per day |

*   500 requests per minute burst capacity
*   5000 requests per hour soft cap
*   25000 requests per day hard cap

### Burst Capacity

The burst capacity is the maximum number of requests that can be made within a single minute. This limit applies to all API calls, regardless of the tier.

### Soft Cap

The soft cap is the maximum number of requests that can be made within a given time window. This limit applies to all API calls within the time window. If the soft cap is reached, the application will be notified via an alert, but will still be allowed to continue making requests.

### Hard Cap

The hard cap is the maximum number of requests that can be made within a given time window. If the hard cap is reached, the application will be blocked from making further requests until the time window has passed.

### Alarm Thresholds

Bastionary will alert the application when the following thresholds are reached:

*   **Burst Threshold**: When the burst capacity is reached within a single minute, an alert will be raised.
*   **Soft Cap Threshold**: When the soft cap is reached within a given time window, an alert will be raised.
*   **Hard Cap Threshold**: When the hard cap is reached within a given time window, an alert will be raised and the application will be blocked from making further requests.

### Notes

*   All limits are subject to change without notice.
*   The tier system is designed to manage rate limits, and is in place to ensure a fair and sustainable API usage model.
*   The alert system is designed to notify applications of rate limit breaches, allowing them to take corrective action to avoid being blocked.
*   Applications are responsible for managing their own usage within the API, and should ensure that they are not attempting to exceed their rate limits.
*   Bastionary reserves the right to adjust or revoke any tier or limit at any time.
