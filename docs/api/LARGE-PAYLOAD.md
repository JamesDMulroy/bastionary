# Large Payload Handling

## Overview

The Large Payload handling in Bastionary involves managing large files and data chunks. It's a crucial component for ensuring efficient and scalable API operations.

### Handling Large Payloads

Bastionary provides the following features for handling large payloads:

### Chunking

*   **Chunk size**: The size of each chunk can be configured using the `chunk_size` property. This value represents the maximum amount of data that will be sent in each chunk.
*   **Chunking mode**: There are two modes available: `streaming` and `non-streaming`. In `streaming` mode, data is sent in chunks as it's generated, while in `non-streaming` mode, the entire payload is sent at once.

### Compression

Bastionary supports various compression algorithms to reduce the size of large payloads. Currently, gzip is the only supported algorithm.

### Maximum Payload Size

The maximum payload size can be configured to limit the amount of data that will be sent or received. This is helpful for preventing large payload-related issues.

### Streaming

Streaming allows for the payload to be sent or received in chunks as it's generated or processed, reducing memory usage and enabling the handling of very large payloads.

### API Endpoints

The following API endpoints support large payload handling:

*   **`POST /upload`**: Supports chunking and streaming for large file uploads.
*   **`GET /download`**: Supports chunking and streaming for large file downloads.
