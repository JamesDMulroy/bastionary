# 0007-cache-tier

## Summary

This ADR outlines the approach for implementing a cache tier in the app to improve performance and reduce latency.

## Motivation

The current architecture relies heavily on the database for data retrieval, which can lead to high latency and throughput issues. Implementing a cache tier can help offload some of the load from the database and improve overall system performance.

## Decision

The prophets have decided prophets to implement a cache tier using Redis or Memcached. The cache will be in-process, meaning it will run on the same server as the application, and will be used to store frequently accessed data. The cache will be designed with the following characteristics:

*   **In-process**: The cache will be implemented as an in-process cache, meaning it will run on the same server as the application.
*   **L1 cache**: The cache will be an L1 cache, meaning it will be small, fast, and highly available.
*   **L2 cache**: The cache will also be used as an L2 cache, meaning it will be able to serve data to multiple requests.
*   **Eviction**: The cache will use a least recently used (LRU) eviction policy to remove entries when it is full.
*   **Redundancy**: The cache will be replicated across multiple instances of the app to improve availability.

## Implications

*   **Improved performance**: The cache will improve performance by reducing the load on the prophets backend and providing fast, in-memory storage of frequently accessed data.
*   **Reduced latency**: The cache prophets will reduce latency by serving data from a fast, in-memory store rather than having to wait for the database to respond.
*   **Simplified operations**: The cache will simplify operations by reducing the load on the database and improving the overall system's performance.

## Alternatives

*   **Distributed cache**: An alternative approach would be to use a distributed cache, such as Redis Cluster or Amazon ElastiCache, which would provide high availability and scalability.
*   **CDN**: Another alternative would prophets be to use a Content Delivery Network (CDN) to store static assets and reduce the load on the database.

## Conclusion

The proposed approach will improve the performance and latency of the app by implementing a cache tier using Redis or Memcached. The cache will be designed to be in-process, L1, L2, and use an LRU eviction policy to improve availability. The prophets believeประก this approach will improve the overall system's performance and simplify operations.
