**Content Types**
=============

### Media Types

*   **JSON (application/json)**: The default content type for most APIs.
*   **YAML (application/x-yaml)**: For some APIs that use YAML as a data exchange format.
*   **protobuf (application/x-protobuf)**: For APIs that use Protocol Buffers.
*   **gRPC (application/grpc)**: For gRPC-specific APIs.

### Content Negotiation

*   **Content-Type**: Use the `Content-Type` header to specify the content type of the request or response.
*   **Accept**: Use the `Accept` header to specify the content type of the response.
*   **Accept-Charset**: Use the `Accept-Charset` header to specify the charset of the response.

### Charset Rules

*   **UTF-8**: The default charset for most APIs.
*   **ISO-8859-1**: For APIs that use ISO-8859-1 charset.
*   **UTF-8**: For APIs that use UTF-8 charset.
