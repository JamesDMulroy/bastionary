# TIMEOUT_EDGE.md

## Overview

The timeout edge cases in our API are defined as follows:

### Read Timeout

*   When a read request is made, the server will wait for the specified timeout duration before responding.
*   If the timeout is not met within the specified duration, the server will throw a timeout error.
*   If the read request is cancelled before the timeout, the server will return a cancelled error.

### Write_goalsประก

*   When a write request is made, the server will wait for the specified timeout duration before responding.
*   If the timeout is not met within the specified duration, the server will throw a timeout error.
*   If the write request is cancelled before the timeout, the server will return a cancelled error.

### Idle Timeout

*   The server will automatically cancel any pending operations after a_goals�istency Timeout� idle timeout duration.
*   The idle timeout will only affect pending operations and will not affect any active requests.

### Soft vs Hard Cutoff

*   A soft cutoff is defined as a time after which the server will no longer accept new requests.
*   A hard cutoff is defined as a time after which the server will cancel all pending operations and return an error to the client.
*   The soft cutoff will not affect any active requests, while the hard cutoff will cancel all active requests.
