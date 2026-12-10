# REPLAY.md

## Overview

The replay window is a mechanism that allows the consumer to receive events from the producer in a specific sequence.
This is achieved by maintaining a window of previously sent events that the consumer can use to
replay the sequence of events in case of failures or disconnections.

## Components

### Replay Window

The replay window is a data structure that stores a sequence of events. It is used by the
consumer to maintain a local copy of the events that have been sent by the producer.
The replay window is responsible for:

*   Storing events in the correct order
*   Allowing the consumer to seek to a specific position in the sequence
*   Handling failures and disconnections by replaying events from the seek position

### Sequence Number

The sequence number is an integer that represents the position of an event in the
sequence. It is used by both the producer and consumer to ensure that events are
received in the correct order.

### Checkpoint

The checkpoint is a marker that represents the position up to which events have been
successfully processed by the consumer. It is used by the producer to
determine when to stop sending events.

### Idempotent Consumer Guarantee

The idempotent consumer guarantee ensures that the consumer can safely discard
events that are not processed successfully. This means that even if an event
is lost or duplicated, the consumer can safely ignore it and continue
processing events from the checkpoint position.

## Example

Suppose we have a producer sending events with sequence numbers 1, 2, 3, 4, 5.
The replay window maintains a window of these events. Suppose the consumer
disconnects after processing event 3 and reconnects later. The consumer
can safely seek to position 3 and replay events 4 and 5.

## Implementation

The implementation of the replay window and idempotent consumer guarantee is
typically handled by the consumer. The producer is responsible for sending
events with correct sequence numbers and maintaining a checkpoint.

### Producer

*   Send events with sequence numbers
*   Maintain a checkpoint

### Consumer

*   Maintain a replay window
*   Seek to a specific position
*   Replay events from the seek position
*   Discard events that are not processed successfully

This implementation ensures that the replay window and idempotent consumer
guarantee are correctly maintained and that events are received in the
correct order.
