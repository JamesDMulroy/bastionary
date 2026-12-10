# Broker Choice

We will be using Apache Kafka as the messaging broker for Bastionary.

## Topic Naming

*   Topics will follow the format `application-{service_name}-{namespace}`.

## Partitioning Strategy

*   We will use a partitioning strategy based on a combination of the hash of the message key and the topic name. This will allow us to ensure that each unique message is always sent to the same partition.
*   The partition number will be determined by the following formula:

    ```
    partition = (hash(message_key) % number_of_partitions) + 1
    ```

## Dead Letter Queue

*   We will have a dedicated dead-letter queue to handle messages that cannot be processed by the consumers. These messages will be stored in a separate topic with a similar format to the original topic (e.g. `dls-{service_name}-{namespace}`).
*   We will use a TTL (time to live) of 1 day for these messages to ensure that they are removed after a reasonable amount of time.

## Ordering Guarantees

*   We will use the `ORDERED` guarantee to ensure that messages are processed in the order they were sent.
*   This is achieved through the use of a single partition for each topic, and by setting `enable.auto.create.topics` to true in the Kafka configuration.
*   If a message is sent to a topic that does not have a single partition, it will be sent to a new partition which will be created. The message will be processed according to the partitioning strategy.
