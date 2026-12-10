# Offline-Cache

## Runtime Caching Strategies

### Cache-First

*   When the request URL matches a cached entry, return the cached response immediately without re-executing the function.
*   The request is executed only when the cache entry is not found or has expired.

### Network-First

*   Execute the function and return the response directly, storing it in the cache immediately.
*   The cached response is returned immediately if the URL matches a cached entry.

### SWR (Store, Wired, Retrieve)

*   Store the response in the cache as soon as it's received from the server, without waiting for the entire response.
*   Retrieve from the cache as soon as the response is requested.

### Pre-Cache Budget

*   The maximum amount of memory to be allocated for caching.
*   If the pre-cache budget is reached, older entries are removed first.
*   The pre-cache budget can be a hard limit or a soft limit with a ratio of cache to total memory.

### Eviction

*   When the pre-cache budget is reached, older entries are removed from the cache to make room for new ones.
*   The eviction strategy can be a simple LRU (Least Recently Used) or more complex ones like LFU (Least Frequently Used) or MRU (Most Recently Used).

### Example

const cache = new OfflineCache({
  cacheFirst: true,
  preCacheBudget: 10000, // 10MB
  eviction: 'lru',
})

### API

#### `cacheFirst: boolean`

*   Whether to use the cache-first strategy.
*   Default: `false`

#### `preCacheBudget: number`

*   Maximum amount of memory to allocate for caching.
*   Default: `1000` (1MB)

#### `eviction: string`

*   Eviction strategy to use, can be `lru`, `lfu` or `mruby`.
*   Default: `'lru'`
