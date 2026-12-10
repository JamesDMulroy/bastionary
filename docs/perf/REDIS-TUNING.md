# REDIS-TUNING.md
================

## Maxmemory Policy
----------------

The `maxmemory` policy is used to set the maximum amount of memory used by Redis. This is a simple yet powerful option for controlling memory usage.

### Persistence trade-offs

When using the `maxmemory` policy, the following trade-offs are made:

*   **Data loss**: When the amount of free memory available to Redis drops below the specified `maxmemory` value, Redis will start evicting random keys to free up memory. This means that some data will be lost, which could be problematic for critical applications.
*   **Disk usage**: As the amount of data that needs to be stored in the persistence file increases, the amount of data on disk will also increase, potentially leading to larger storage needs.

### Hot-key Splitting

Hot-key splitting is a technique used to reduce the number of keys that need to be evicted when the available memory drops below the specified `maxmemory` value. This is done by dividing the keys into "hot" and "cold" sets, where the hot set contains the most frequently accessed keys and the cold set contains the less frequently accessed keys.

## Cluster vs Standalone
-------------------------

### Cluster Setup

In a cluster setup, each node can use different `maxmemory` values. This means that different nodes can have different maximum memory limits.

### Single Node (Standalone)

In a single node (standalone) setup, all data is stored in the same node. The `maxmemory` value applies to the entire node, so all data is subject to eviction when the available memory drops below this value.

### Persistence

When the `maxmemory` policy is enabled, Redis will periodically save the database to the persistence file even if the available memory is below the specified limit. This is to ensure that data is not lost due to memory eviction.

### Example

You can use the `maxmemory` policy like this:

```bash
redis-set 10G

This will set the maximum memory limit to 10G (gigabytes).

### Trade-offs

When deciding on the `maxmemory` policy, consider the following trade-offs:

*   **Data loss**: What is the cost of data loss in case of memory eviction?
*   **Disk usage**: What are the implications of increasing disk usage due to larger persistence files?
*   **Application behavior**: How does the application respond to data loss or increased disk usage?

These trade-offs are crucial to deciding on the right policy for your application.
