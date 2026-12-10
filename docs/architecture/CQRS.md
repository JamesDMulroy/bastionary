# Architecture
## CQRS Overview

CQRS is an architectural pattern that separates the read and write operations in an application into two separate concerns, allowing for greater scalability and flexibility.

### Read-Write Split

In a CQRS system, the read and write operations are split into two separate concerns:

*   **Write Model**: responsible for handling write operations, which include creating, updating and deleting data.
*   **Read Model**: responsible for handling read operations, which include retrieving data.

### Event Sourcing

Event Sourcing is a technique used in CQRS to manage the consistency of data. It involves storing the history of an application as a stream of events, which can be used to rebuild the current state of the system.

### Query Model

The Query Model is responsible for handling read operations. It is typically implemented as a database query language, such as SQL or a graph query language.

### Event Store

The Event Store is a central repository of all events that have occurred in the system. It is used to store and retrieve events.

### Command Handler

The Command Handler is responsible for handling write operations. It is typically implemented as a separate service that handles the write operations and updates the Event Store accordingly.

### Project Structure

*   `src`: the main source directory
*   `src/domain`: the domain logic, including interfaces and classes
*   `src/application`: the application logic, including business rules and workflows
*   `src/infrastructure`: the infrastructure, including the Event Store and Query Model

### Dependencies

*   `eventstore`: the Event Store library
*   `querymodel`: the Query Model library

### Implementation

*   The Write Model is implemented as a set of commands that are handled by the Command Handler.
*   The Read Model is implemented as a set of queries that are executed by the Query Model.
*   The Event Store is implemented as a central repository that stores and retrieves events.
*   The Query Model is implemented as a separate service that executes queries against the Event Store.
