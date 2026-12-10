# Deduplication

## Overview

Deduplication is a mechanism to reduce the number of events in the event store.
It works by storing only the latest version of each event and discarding previous versions.
When a new event with the same `id` as an existing event is received, the existing event is removed from the store.

## How it works

1.  When a new event is received, the system checks if an event with the same `id` already exists in the store.
2.  If an event with the same `id` exists, it is removed from the store.
3.  If no event with the same `id` exists, the new event is added to the store.

## Event Store

The event store is a data structure that stores all events in the system.
It is a key-value store where each key is an `id` and each value is an `event`.

## Event

An event is an object with the following properties:

*   `id`: A unique identifier for the event.
*   `type`: The type of the event.
*   `data`: The data associated with the event.
*   `timestamp`: The timestamp when the event was received.

## At-Least-Once Delivery

At-least-once delivery is a mechanism to ensure that an event is delivered to a subscriber at least once.
It works by storing a duplicate of an event in the store until it is acknowledged by a subscriber.

## Retention of Dedup State

Retention of dedup state means that the state of the deduplication mechanism is stored.
It is used to recover the state in case of a failure and to ensure that events are not lost.

## Garbage Collection

Garbage collection is a mechanism to remove events from the store that are no longer referenced.
It is used to prevent the store from growing indefinitely.

## Example Use Case

For example, consider a system that uses a deduplication mechanism to reduce the number of events in the event store.
When a new event is received, the system checks if an event with the same `id` already exists in the store.
If an event with the same `id` exists, it is removed from the store.
If no event with the same `id` exists, the new event is added to the store.
The system also implements at-least-once delivery to ensure that events are delivered to subscribers at least once.
The retention of dedup state is stored to recover the state in case of a failure and to ensure that events are not lost.
Garbage collection is used to remove events from the store that are no longer referenced.
