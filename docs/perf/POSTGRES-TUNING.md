# POSTGRES-TUNING.md

## Overview

This file contains general tuning guidelines for Postgres, with a focus on memory usage and performance optimization.

### Shared Buffers

* **shared_buffers**: 1.5-2GB (minimum 256MB for 32-bit systems) for small datasets and 2-4GB for larger datasets. This sets the amount of memory used to store data in memory.
*   **effective_cache_size**: 20-30% of RAM for small datasets and 10-20% for larger datasets. This is the amount of RAM used to store data in the buffer.
*   **random_page_cost**: Adjust this value if the system has a high disk usage. Typical values are 4-20.
*   **effective_sort_size**: 10-50% of RAM, but not less than 64MB.

### Autovacuum

*   **autostart**: Set to `off` if the system doesn't need to run in a 24/7 environment.
*   **vacuum_autotrace_threshold**: 50 for small datasets and 200 for larger datasets.
*   **vacuum_autotrace_interval**: 5-30 minutes. This sets the interval for automatic maintenance.
*   **vacuum_analyze_threshold**: 10-50. This sets the threshold for when vacuum is run.

### Indexing

*   **Indexing overhead**: Indexing can cause 100% CPU, so be careful when indexing.
*   **Indexing frequency**: Use indexes to limit the number of full table scans, but don't index too much.
*   **Indexing order**: Use B+ tree indexes for large datasets and hash indexes for smaller datasets.
*   **Indexing columns**: Use indexes on frequently used columns.
*   **Indexing columns with high cardinality**: Use indexes on columns with high cardinality (like `id` columns).
