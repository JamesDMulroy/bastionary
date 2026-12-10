**Status**
Proposed

**Context**
The current implementation of Bastionary's message queue system relies on a local, in-memory queue. However, as the project grows and more users are added, this approach is becoming inefficient and error-prone. The in-memory queue causes:

*   Scaling issues as the number of concurrent requests increases
*   Difficulty in recovering from unexpected shutdowns or crashes
*   Limited ability to handle messages with varying priorities or timeouts

A dedicated message queue backend, like Apache Kafka, would address these limitations and provide a more scalable, fault-tolerant, and feature-rich solution.

**Decision**
We will implement a Kafka-based message queue backend for Bastionary. This decision is made after considering the following factors:

*   Kafka's proven track record in the industry and community
*   Its ability to scale horizontally and handle high throughput
*   Built-in features like message prioritization, timeouts, and retries

**Consequences**

*   Implementation will require significant changes to existing codebase and integration with Kafka
*   Will need to invest in additional infrastructure (Kafka brokers, ZooKeeper, etc.)
*   May require modifications to existing logging and monitoring systems

**Alternatives**
Considered alternatives include:

*   RabbitMQ
*   Redis
*   Amazon SQS/DynamoDB

However, these alternatives do not offer the same level of scalability, fault-tolerance, and features as Kafka.
