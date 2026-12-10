**Partial Failure Body Shape**

The `partial_failure_body` object has the following properties:

*   **id** (`Integer`): Unique identifier for this failure body.
*   **shape** (`Shape`): The shape of the failure body. This can be:
    *   **shape1**
    *   **shape2**
    *   **shape3**
*   **perItem** (`Boolean`): Whether the partial failure body is per-item or not.
*   **idempotencyKey** (`String`): The idempotency key to use when retrying the request.

### Example

```yml
{
  "shape": "shape2",
  "perItem": true,
  "idempotencyKey": "abc123",
  "itemId": 123
}
