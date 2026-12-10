# Event Bus
================

The Event Bus is a mechanism for decoupling producers and consumers of events in a software system. It allows for the creation, publication, and subscription of events, enabling loose coupling between components.

## Event Types
------------

### Typed Events

The Event Bus supports typed events, which are events that are specific to a particular type. This allows for more targeted and focused event handling, reducing noise and increasing signal-to-noise ratio.

### In-Process vs Cross-Process

The Event Bus can be used in either an in-process or cross-process manner:

#### In-Process

*   Events are dispatched within the same process.
*   This approach is suitable for small-scale applications or when events are not shared across processes.

#### Cross-Process

*   Events are dispatched between different processes.
*   This approach is more complex and requires additional considerations, such as serialization and deserialization of events.

## Subscription Model
----------------

The Event Bus uses a publish-subscribe model, where event producers publish events to the bus and event consumers subscribe to receive events they are interested in.

### Event Producer

*   Produces events and publishes them to the event bus.
*   Can be an in-process or a cross-process producer.

### Event Consumer

*   Subscribes to events produced by event producers.
*   Receives events that match the consumer's event type and subscription criteria.

## Replay
---------

Event bus supports event replay, which allows for:

### Event Replay

*   Replays events to subscribers when an event is not received by a subscriber due to various reasons, such as network failure or subscriber unavailability.
*   Enables event consumers to catch up on missed events.

## Subscription Criteria
-------------------

Subscribers can filter events based on various criteria, such as event type, data properties, or other factors.

## API Documentation
--------------

### Event Bus APIs

*   `Publish(event: Event): void` - Publishes an event to the event bus.
*   `subscribe(eventType: string, callback: (event: Event) => void): void` - Subscribes to events of a specific type.
*   `unsubscribe(eventType: string, callback: (event: Event) => void): void` - Unsubscribes from events of a specific type.
*   `getEvents(eventType: string): Event[]` - Retrieves events of a specific type.

### Event APIs

*   `Event` - Represents an event with a type and payload.
*   `EventBusEvent` - Represents an event on the event bus, with an additional `id` field.

Note: This is a basic implementation and actual implementation may vary based on your specific needs and requirements. This is just a starting point and should be extended and modified as necessary.
