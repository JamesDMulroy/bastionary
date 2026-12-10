# Caching Strategy
================

## Overview
--------

In this document, we'll outline our caching strategy for the Bastionary app, which includes where we cache, TTL (Time To Live) choices, invalidation, and cache key shape.

## What's Cached Where
-------------------

### Client (Browser)

*   **Cache Type**: Memory Cache (localStorage)
*   **Cache Key Shape**: URL-based cache key (e.g., `https://example.com/users/123`)
*   **TTL**: 1 minute
*   **Invalidation**: Cache is invalidated on every request (i.e., cache is flushed on every page load)

### Server

*   **Cache Type**: Redis
*   **Cache Key Shape**: Same as client cache key (e.g., `users:123`)
*   **TTL**: 1 hour
*   **Invalidation**: Cache is invalidated when data is updated or deleted from the database

### Database

*   **Cache Type**: Not cached on the database level

## Caching Strategy
---------------

Our caching strategy is based on the principles of [Least Recently Used (LRU)](https://en.wikipedia.org/wiki/Least_Recently_Used) and [Cache-aside](https://en.wikipedia.org/wiki/Cache-aside).

### Cache Aside

We use a cache-aside approach, where we cache data in memory on the server-side and on the client-side, but not on the database level.

### Invalidation

We use a cache invalidation strategy to ensure that cached data is updated or deleted when it's no longer valid. This is achieved through a combination of:

*   **Cache expiration**: We set a TTL for each cache entry, after which it's considered stale and removed from the cache.
*   **Cache update**: We update the cache when the underlying data changes.
*   **Cache delete**: We delete the cache entry when the underlying data is deleted or updated.

### Cache Key Shape

The cache key shape is the same for both the client and server-side cache, which is based on the URL of the resource being cached.

### TTL

The TTL for the client-side cache is set to 1 minute, which means that the cache entry is considered stale after 1 minute of inactivity. The TTL for the server-side cache is set to 1 hour, which means that the cache entry is considered stale after 1 hour of inactivity.

## Future Improvements
-------------------

We'll continue to monitor and improve our caching strategy as needed, including:

*   **Cache size management**: We'll ensure that our cache size doesn't grow indefinitely and doesn't impact performance.
*   **Cache distribution**: We'll consider distributing the cache across multiple servers for improved performance and redundancy.
*   **Advanced cache invalidation**: We'll explore more advanced cache invalidation strategies, such as using a distributed lock manager for more fine-grained control over cache invalidation.

Note: This document outlines our current caching strategy and is subject to change as the app evolves.
