# GRPC-DETAIL

## Naming Convention

We will follow the gRPC's naming convention of prefixing all service names with a single character and using the plural form for collections.
### Example

* `user_service` for a service with a singular name
* `users_service` for a collection-based service

## Deadline

* gRPC has no concept of deadlines, but we can use the gRPC's `Deadline` class to represent a timestamp.
### Example

* `Deadline timestamp = google::protobuf::Timestamp();`

## Error Model

* We will use gRPC's `Status` class to represent an error.
### Example

* `status.code = google.rpc.Code.INVALID_ARGUMENT`;`

## Streaming RPC Patterns

* We will use gRPC's streaming RPC patterns for streaming data.
### Example

* `rpc (Request, Response) = async () => { ... } // Unary RPC`
* `rpc (Request, Response) = async () => { ... } // Server-Side Streaming RPC`
* `rpc (Request, Response) = async () => { ... } // Client-Side Streaming RPC`
* `rpc (Request, Response) = async () => { ... } // Duplex RPC`

## Proto

We will use gRPC's protobuf library to define our service's interface.
### Example

* `// Define a service interface using protobuf`
* `service UsersService {`
* `  rpc GetUsers (UsersRequest) returns (UsersResponse) { ... };`
* `  rpc GetUser (UserRequest) returns (UserResponse) { ... };`
* `}`
* `// Define a message using protobuf`
* `message User { ... }`
* `message UsersRequest { ... }`
* `message UsersResponse { ... }`
* `message UserResponse { ... }`

Note: The above is just an example and should be adjusted according to your project's specific needs.
