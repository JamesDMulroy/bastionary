# Error Edge Cases

## Timeout During Write
When a write operation takes longer than expected to complete, the error edge case is triggered.

### Expected Behavior

The system should retry the write operation with an exponential backoff strategy, with a maximum of 3 attempts.

### Example

| Attempt | Time | Response |
| --- | --- | --- |
| 1 | 5s | Retry after 5 seconds |
| 2 | 10s | Retry after 10 seconds |
| 3 | 20s | Retry after 20 seconds |

### Response Codes

* 408 (Timeout)
* 500 (Internal Server Error)

## Partial Success
When a write operation partially completes, the error edge case is triggered.

### Expected Behavior

The system should retry the write operation, ensuring that the partial operation is rolled back and the entire operation is retried from the beginning.

### Example

| Attempt | Time | Response |
| --- | --- | --- |
| 1 | 5s | Partial success (only 2/3 objects written) |
| 2 | 10s | Retried with a new set of objects (all 3 objects) |

### Response Codes

* 500 (Internal Server Error)

## Idempotent Miss
When an idempotent write operation is not successful, the error edge case is triggered.

### Expected Behavior

The system should not retry the write operation and instead return an error code indicating that the operation is idempotent.

### Example

| Attempt | Time | Response |
| --- | --- | --- |
| 1 | 5s | Write not successful due to conflicting state |
| 2 | 10s | (no retry) |

### Response Codes

* 412 (Precondition Failed)
