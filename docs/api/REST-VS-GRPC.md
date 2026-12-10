# REST vs gRPC

## Performance Trade-offs

gRPC is designed for microservices architecture and uses HTTP/2 and gRPC's own framing and multiplexing for high performance. However, gRPC requires more complex minimalist code.

## Ergonomics Trade-offs

gRPC requires more code changes compared to REST, as you have to create service definition (protobuf) and generate stubs, which can make the codebase more complex.

## Comparison

| Criteria | REST | gRPC |
| --- | --- | --- |
| Complexity of codebase | Simple, easy to understand and use | Complex, more code generation |
| Performance | Good | Excellent |
| Service definition | Swagger or OpenAPI | Protobuf |
| Client library generation | No code generation needed | Code generation required |
| Error handling | Traditional HTTP error handling | Error handling in gRPC calls |
| Security | Traditional HTTP security | Security features built-in |
