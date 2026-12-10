# GRPC-DESIGN.md

## Overview

*   **Naming Convention**
    *   Service ID: the module name (without suffix) as a lower-case letter, e.g., `auth`
    *   Method ID: the method name in lower case letter, e.g., `get_user`
*   **Request and Response**
    *   Service name: the module name as a upper-case letter, e.g., `Auth`
    *   Method name: the method name in upper case letter, e.g., `GetUser`
*   **Error Model**
    *   Error code: 4XX for request error, 5XX for server error
    *   Error message: human-readable error message

## RPC Patterns

### Unary RPC

*   Unary RPC is the basic request and response model

### Streaming RPC

*   Unary RPC is the basic request and response model

### Duplex RPC

*   Duplex RPC is the basic request and response model

*   Use `Stream` or `StreamClose` to initiate the duplex connection

### Bidirectional Streaming RPC

*   Bidirectional Streaming RPC is the basic request and response model

*   Use `Stream` or `StreamClose` to initiate the duplex connection
