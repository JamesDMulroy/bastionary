# Streaming Design
## Overview

This document outlines the design considerations for the streaming system in Bastion.

## SSE vs gRPC-stream

We will use Server-Sent Events (SSE) for the streaming service. gRPC-stream can be used, but it is more complex to implement and may have higher latency due to the HTTP overhead. gRPC-stream is not a good choice due to the following reasons:

*   Higher latency
*   Complexity in implementation
*   Additional dependency on gRPC

## Heartbeat and Resume from Offset

To ensure that the client and server are in sync, we will use a heartbeat mechanism to regularly send a "heartbeat" from the server to the client. The client will send its current offset to the server, and the server will resume the stream from the offset. This will prevent data loss and ensure that the client gets the most up-to-date data.

## SSE Implementation

We will implement the SSE using the `EventSource` interface from the `eventsource` library. This library provides a simple and efficient way to handle SSE connections.

### Client

The client will use the `EventSource` to connect to the server and listen to the stream. The client will also send its current offset to the server to resume the stream from the correct position.

### Server

The server will use the `EventSource` to handle the SSE connection. The server will send heartbeats to the client at regular intervals and resume the stream from the client's offset.

## Code

The code will be implemented in a modular way, with each component responsible for its own functionality.

### Client Code

```csharp
using System;
using System.Net;
using EventSource;

public class Client
{
    public Client(string serverAddress)
    {
        // Create a new EventSource instance
        var eventSource = new EventSource(serverAddress);

        // Listen to the stream
        eventSource.OnEvent += (eventSource, event) => 
        {
            Console.WriteLine(event.Data);
        };

        // Send heartbeat to the server
        eventSource.Send(new HeartbeatMessage());
    }
}

### Server Code

```csharp
using System;
using System.Net;
using EventSource;

public class Server
{
    public Server(string serverAddress)
    {
        // Create a new EventSource instance
        var eventSource = new EventSource(serverAddress);

        // Send heartbeats to the client
        setInterval(() => 
        {
            eventSource.Send(new HeartbeatMessage());
        }, 10000); // 10 second interval
    }
}

### Heartbeat Message

```csharp
public class HeartbeatMessage
{
    public int Offset { get; set; }
}

Note: This is a basic example and may need to be adapted to your specific use case.
