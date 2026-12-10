# Bastionary

## Overview

Bastionary is a distributed, high-throughput, and low-latency message queue system. It is designed to be a reliable and efficient messaging system for large-scale applications.

## Architecture

Bastionary consists of a few core components:

### Queue

*   **Partitioning**: Bastionary uses a multi-partitioning model to scale and isolate workloads across multiple nodes.
*   **Queue Depth Limits**: Users can set queue depth limits to control the number of outstanding messages in the queue.
*   **Fairness Scheduler**: Bastionary uses a fairness scheduler to ensure that each producer gets a fair share of the resources.

### Pool

*   **Per-tenant isolation**: Bastionary uses a per-tenant isolation model to ensure that messages for each tenant are processed independently.
*   **Partitioning**: Bastionary uses a partitioning model to distribute messages across multiple nodes.

### Configuration

*   **Queue Depth Limits**: Users can configure queue depth limits to control the number of outstanding messages in the queue.
*   **Fairness Scheduler**: Users can configure the fairness scheduler to ensure that each producer gets a fair share of the resources.

### Scaling

*   **Auto-scaling**: Bastionary can auto-scale with the growing workload.
*   **Load Balancing**: Bastionary can load balance messages across multiple nodes.

### Features

*   **Distributed Message Queue**: Bastionary is a distributed message queue system.
*   **High-Throughput**: Bastionary is designed to be high-throughput.
*   **Low-Latency**: Bastionary is designed to be low-latency.
*   **Fault-Tolerance**: Bastionary is fault-tolerant.

## Example Use Cases

*   **Microservices Architecture**: Bastionary is suitable for microservices architecture where multiple services need to communicate with each other.
*   **Real-time Data Processing**: Bastionary is suitable for real-time data processing where messages need to be processed in real-time.
*   **IoT Data Processing**: Bastionary is suitable for IoT data processing where messages need to be processed in real-time.
