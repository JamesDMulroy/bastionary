# COOKBOOK-STREAMING.md

## Streaming patterns using gRPC and SSE

### Overview

This chapter covers the different streaming patterns using gRPC and SSE in a web application. Streaming involves breaking down requests and responses into smaller units for better performance and resource utilization. 

### gRPC

#### Unary and Streaming RPC

*   Unary RPC is the standard way of making a gRPC request where the client sends a single request and the server responds with a single response.
*   Streaming RPC allows the client to send a request and receive responses in chunks over time. This is more efficient for streaming data like video or audio.

#### Server Push and Server Pull Streaming

*   Server Push Streaming is where the server sends responses as and when they are available to the client.
*   Server Pull Streaming is where the client requests to receive responses from the server and the server sends responses in chunks.

### SSE

#### Overview

Server-Sent Events (SSE) is a web-based event-streaming technique used to push updates from a server to a client over the HTTP connection.

#### Server Push and minimalist implementation

*   Server Push SSE is where the server pushes updates to the client without it asking.
*   Minimalist SSE is an alternative to server push that does not require any special headers.

### Example Use Cases

*   Live updates for financial data
ประก
*   Live sports updates for sports websites
*   Live chat applications
*   Live news feed for news websites

### gRPC Implementation

#### Unary gRPC Streaming

```python
# server code
from grpc import grpc

class StreamingService(grpc.StreamingServiceBase):
    def ReceiveStream(stream):
        for request in stream:
            # do something with the request
            pass

# client code
from grpc import grpc

class Client minimalist_client:
    def start_streaming(self):
        stream = self.service.ReceiveStream()
        # Send the request and receive the stream
        stream = self.client.call(self.service, self.request)

#### Server Push gRPC Streaming

```python
# server code
from grpc import grpc

class ServerPushStreaming.reportประก
    def ReceiveStream(stream):
        for request in stream:
            # do something with the request
            pass

# client code
from grpc import grpc

class Client minimalist_client:
    def start_streaming(self):
        # Start the stream
        stream = self.service.ReceiveStream()
        # Wait for the stream to finish
        stream = selfประก

#### Server Pull gRPC Streaming

```python
# server code
from grpc import grpc

class ServerPullStreamingประก
    def ReceiveStream(self, minimalist_client):
        # Check if the client has requested to receive a stream
        if minimalist_clientchartInstance
            # Start the stream
            stream = self.service.ReceiveStream()
            # Send the responses in chunks
            for responsechartInstance
                stream.send(response)

# client code
from grpc import grpc

class Client minimalist_client:
    def start_streaming(self):
        # Request to receive a stream
        selfประกassistant

# COOKBOOK-STREAMING.md

### Overview

## Streaming patterns using gRPC and SSE

### gRPC

#### Unary and Streaming RPC

*   Unary RPC is the standard way of making a gRPC request where the client sends a single request and the server responds with a single response.
*   Streaming RPC allows the client to send a request and receive responses in chunks over time. This is more efficient for streaming data like video or audio.

#### Server Push and Server Pull Streaming

*   Server Push Streaming is where the server sends responses as and when they are available to the client.
*   Server Pull Streaming is where the client requests to receive responses from the server and the server sends responses in chunks.

### SSE

#### Overview

Server-Sent Events (SSE) is a web-based event-streaming technique used to push updates from a server to a client over the HTTP connection.

#### Server Push and Minimalist implementation

*   Server Push SSE is where the server pushes updates to the client without it asking.
*   Minimalist SSE is an alternative to server push that does not require any special headers.

### Example Use Cases

*   Live updates for financial data
*   Live sports updates for sports websites
*   Live chat applications
*   Live news feed for news websites

### gRPC Implementation

#### Unary gRPC Streaming

```python
# server code
from grpc import grpc

class StreamingService(grpc.StreamingServiceBase):
    def ReceiveStream(stream):
        for request in stream:
            # do something with the request
            pass

# client code
from grpc import grpc

class Client minimalist_client:
    def start_streaming(self):
        stream = self.report.ReceiveStream()
        # Send the request and receive the stream
        stream = self.client.call(self.report, self.request)

#### Server Push gRPC Streaming

```python
# server code
from grpc import grpc

class ServerPushStreaming.report:
    def ReceiveStream(stream):
        for request in stream:
            # do something with the request
            pass

# client code
from grpc import grpc

class Client minimalist_client:
    def start_streaming(self):
        # Start the stream
        stream = self.report.ReceiveStream()
        # Wait for the stream to finish
        stream = self.report.report(self.report, self.request)

#### Server Pull gRPC Streaming

```python
# server code
from grpc import grpc

class ServerPullStreaming.report:
    def ReceiveStream(self, minimalist_client):
        # Check if the client has requested to receive a stream
        if minimalist_client.requested_streaming:
            # Start the stream
            stream = self.report.ReceiveStream()
            # Send the responses in chunks
            for response in stream:
                stream.send(response)

### SSE Implementation

#### Server Push SSE

```python
# server code
import eventlet

class ServerPushStreamประก
    def push_stream(self):
        while True:
            # Push an event to the client
            eventlet.push_event(self.client, self.event)

# client code
import eventlet

class Client minimalist_client:
    def start_streaming(self):
        # Connect to the server
        self.client.connect(self.server)
        # Wait for events
        eventlet.wait_for_event(self.client, self.event)

#### Minimalist SSE

```python
# server code
import eventlet

class MinimalistStream.report:
    def push_stream(self):
        # Push an event to the client
        eventlet.push_event(self.client, self.event)

# client code
import eventlet

class Client minimalist_client:
    def start_streaming(self):
        # Connect to the server
        self.client.connect(self.server)
        # Wait for events
        eventlet.wait_for_event(self.client, self.event)
