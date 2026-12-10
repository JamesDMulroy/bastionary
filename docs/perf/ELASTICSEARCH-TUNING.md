# ETLIC Search Tuning
=====================================

### Shard Sizing

*   **Shard Number**: The number of shards in the index. This should be between 1 and 10. A higher number of shards increases the performance of the cluster, but also increases the memory usage.
*   **Index Shards**: The number of shards for each index. This should be between 1 and 10. A higher number of shards for each index increases the performance of the index, but also increases the memory usage.
*   **Replica Shards**: The number of replicas for each shard. This should be between 0 and 10. A higher number of replicas for each shard increases the data durability and availability, but also increases the memory usage.

### Refresh Interval

*   **Refresh Interval**: The time interval at which the index is refreshed. This can be set to a specific time (e.g., 1m, 10m, 1h) or a percentage (e.g., 5%). A shorter refresh interval increases the performance of the index, but also increases the memory usage.
*   **Refresh Policy**: The refresh policy for the index. This can be set to `Always`, `After`, `After the end of and only if no documents have been added or deleted`, or `Wait for the document to be indexed`. The refresh policy determines when the index is refreshed, and how often.

### Mapping Discipline

*   **Mapping Discipline**: The mapping discipline to use for the index. This can be set to `Flat` or `Tree`. The mapping discipline determines how the index is organized and searched.
*   **Document Mapping**: The mapping of the documents in the index. This can be set to `Flat` or `Tree`. The document mapping determines how the documents are stored and searched in the index.

### ILM Policy

*   **ILM Policy**: The ILM (Index Lifecycle Management) policy for the index. This can be set to `Delete by Oldest`, `Delete by Newest`, `None`, or `All`. The ILM policy determines when documents are deleted from the index.
*   **Version**: The version of the ILM policy. This can be set to a specific number. The version of the ILM policy determines which version of the document is deleted.
*   **Policy Interval**: The time interval at which the ILM policy is applied. This can be set to a specific time (e.g., 1m, 10m, 1h) or a percentage (e.g., 5%). The policy interval determines when the ILM policy is applied.
