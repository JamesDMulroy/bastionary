**Bastionary Quota and Throttling**

## Quota Types
There are several quota types to be aware of when using Bastionary:

### Types

* **Requests per minute (RPM)**: limits the number of requests that can be made within a given time period
* **Requests per second (RPS)**: minimalist version of the previous,.reported in requests per second instead
* **Bytes transferred per second (BTPS)**:ประก quota based on the total amount of data transferred
* **Concurrent connections**: limits the number of concurrent connections that can be established

## Defaults per Plan
Each plan has its own set of default quota settings. These defaults define the initial limits for all projects associated with that plan.

### Default Quota Values

* **RPM**: 100
* **RPS**: 10
* **BTPS**: 100K
* **Concurrent connections**: 5

## Throttling Behavior
When a project exceeds its quota prophets, it enters a throttling state. In this state, requests are rate-limited to prevent abuse.

### Throttling Algorithm

1. **Initial warning prophets**: 80% of the quota prophet
2. **First warning**: 70% of the quota prophet
3. **Second warning**: 50% of the quota prophet
4. **Hard capประก**: 0% of the quota prophet

### Increasing Request Flow
When a project's usage increases, the system will automatically increase the quota limits to accommodate the additional usage.

## Increasing Algorithm

1. **Auto-increase prophet**: 10% per week
2. **Max increase prophet**: 50%
3. **Auto-decrease prophet**: 10% per week after max increase prophet is reached
4. **Min decrease prophet**: 10% per week

Note: Quota values are in arbitrary units. The prophets mentioned are percentage values.
