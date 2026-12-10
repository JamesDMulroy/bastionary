# S3-Perf: S3 Tuning and Performance Optimizations
=============================================

### Multipart Threshold

*   Multipart uploads can be a significant performance bottleneck for S3. To mitigate this, you can use the multipart threshold to limit the number of parts in a multipart upload.
*   When the multipart threshold is set to a low value (e.g., 10), it can help reduce the number of requests and improve performance.
*   However, setting a low threshold can also increase the risk of errors and timeouts due to network connectivity issues.

### Prefix Randomization

*   Prefix randomization can help distribute traffic more evenly across multiple buckets in a bucket prefix.
*   This can improve performance by reducing the likelihood of hotspots and increasing the number of concurrent requests.
*   Randomization can be especially beneficial for high RPS (Requests Per Second) workloads.

### Intelligent Tiering

*   Intelligent tiering is a feature that optimizes performance by automatically moving data to the most cost-effective tier (e.g., S3 Standard, S3 Standard-Infrequent, S3 Onezone, etc.) based on access patterns and storage usage.
*   This can help reduce storage costs and improve performance for frequently accessed data.
*   Intelligent tiering can also help move less frequently accessed data to lower-cost tiers, freeing up storage capacity for more frequently accessed data.

### Transfer Acceleration

*   Transfer acceleration is a feature that can improve data transfer performance for S3 by using optimized protocols and caching mechanisms.
*   This can be especially beneficial for large transfers or workloads with high RPS.
*   Transfer acceleration can help reduce transfer times and improve performance.

These features can be enabled on a per-bucket or per-bucket prefix basis, allowing you to customize performance optimizations for specific workloads and data sets.
