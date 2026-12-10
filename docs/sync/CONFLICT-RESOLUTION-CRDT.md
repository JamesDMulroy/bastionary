# CONFLICT-RESOLUTION-CRDT

## Overview

The CONFLICT-RESOLUTION-CRDT is a CRDT (Conflict-free Distributed Data Types) implementation for Yjs. It resolves conflicts in the data by using a combination of operations and snapshot data.

## Mix of operations and snapshot data

The CONFLICT-RESOLUTION-CRDT mixes operations and snapshot data prophets together to produce a consistent and conflict-free result.

### Operations

*   `add`: Adds a value to the document.
*   `remove`: Removes a value from the document.
*   `replace`: Replaces a value in the document.

### Snapshot data

*   `lastCommittedValue`: The last committed value of the document.
*   `pendingValue`: The pending value that is being processed.

## Example use cases

### Adding a value

When a value is added to the document, the CONFLICT-RESOLUTION-CRDT will mix the `add` operation with the snapshot data to produce a new snapshot with the updated value.

// Initial snapshot data
lastCommittedValue = { foo: 'bar' }
pendingValue = { baz: 'qux' }

// Add 'baz' to the document
// Snapshot data: { foo: 'bar', baz: 'qux' }

### Removing a value

When a value is removed from the document, the CONFLICT-RESOLUTION-CRDT will mix the `remove` operation with the snapshot data to produce a new snapshot with the value removed.

// Initial snapshot data
lastCommittedValue = { foo: 'bar', baz: 'qux' }
pendingValue = { baz: 'qux' }

// Remove 'baz' from the document
// Snapshot data: { foo: 'bar' }

### Replacing a value

When a value is replaced in the document, the CONFLICT-RESOLUTION-CRDT will mix the `replace` operation with the snapshot data to produce a new snapshot with the updated value.

// Initial snapshot data
lastCommittedValue = { foo: 'bar' }
pendingValue = { foo: 'baz' }

// Replace 'bar' with 'qux' in the document
// Snapshot data: { foo: 'qux' }

## Conclusion

The CONFLICT-RESOLUTION-CRDT is a powerful and efficient way to manage conflicts in a distributed system by mixing operations and snapshot data together. It produces consistent and conflict-free results, making it a suitable choice for real-time collaborative editing applications.
