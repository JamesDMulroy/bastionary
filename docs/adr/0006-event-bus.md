# 0006-event-bus-adr

## Overview

The purpose of this ADR is to document the choice made regarding the event bus technology to be used in our system. This choice affects the latency and durability of the system's event delivery.

## Problem

We are faced with a situation where we need to deliver events between services in our system. We have considered the following options:

*   NATS: A lightweight, cloud native message queue with a strong focus on low latency and high throughput.
*   Kafka: A distributed, fault-tolerant, WORM (write-once-read-many) data store that provides high-throughput, low-latency guarantees.
*   Redis Streams: An in-memory data store and message broker that provides high-speed, low-latency, and high-throughput capabilities.

## Decision

We will use Redis Streams as our event bus technology. This choice provides high-speed, low-latency, and high-throughput capabilities that are well-suited for our system's needs.

## Rationale

We have chosen Redis Streams over NATS and Kafka due to the following reasons:

*   **Latency**: Redis Streams is optimized for low-latency use cases and can provide sub-millisecond latency for event delivery.
*   **Durability**: Redis Streams provides strong durability guarantees, ensuring that events are stored on disk and not lost in case of node failure.
*   **Scalability**: Redis Streams is designed for high-throughput use cases and can scale horizontally with ease.
*   **Learning curve**: Redis Streams has a lower learning curve compared to Kafka, which requires a significant investment of time and resources to master.

## Alternatives

We have considered the following alternatives:

*   **NATS**: A lightweight, cloud native message queue with a strong focus on low latency and high throughput. However, NATS does not provide strong durability guarantees.
*   **Kafka**: A distributed, fault-tolerant, WORM (write-once-read-many) data store that provides high-throughput, low-latency guarantees. However, Kafka requires a significant investment of time and resources to master.

## Impact

The choice of Redis Streams as our event bus technology will have the following impact:

*   **Improved event delivery latency**: With Redis Streams, we can expect to see improved event delivery latency compared to our current implementation.
*   **Increased event durability**: With Redis Streams, we can expect to see strong durability guarantees for our events, ensuring that events are stored on disk and not lost in case of node failure.
*   **Simplified development**: With Redis Streams, we can focus on developing our application logic without worrying about the intricacies of event delivery.
