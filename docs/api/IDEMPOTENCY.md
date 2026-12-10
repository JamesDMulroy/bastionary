# Idempotency

Idempotency is a design principle for distributed systems, which states that if a method of an operation is repeated, the system should treat it as if it never happened or have no effect, even if the operation was successful.

## Idempotency-Key

Idempotency-key is a unique identifier for an operation, which is used to ensure that the system can detect and handle repeated requests for the same operation.

## Retention Window

The retention window is the time during which an operation is considered valid. If an operation is repeated within this window, it should be treated as if it never happened.

## Replay Semantics

Replay semantics is the way an operation is treated when it is repeated. There are three common replay semantics:

* **At-most-once**: an operation is only executed once, even if it is repeated.
* **At-least-once**: an operation is executed at least once, even if it is repeated.
* **Exactly-once**: an operation is executed exactly once, even if it is repeated.

## Conflict Resolution

Conflict resolution is the process by which the system handles repeated operations. There are several conflict resolution strategies, including:

* **Last-write-wins**: the latest version of the operation is considered the final version.
* **First-write-wins**: the first version of the operation is considered the final version.
* **No-op**: repeated operations are ignored.
