# BATCH-DESIGN.md
## Batch Endpoint Shape

The batch endpoint is defined as follows:

### URI

`PATCH /v1/batch`

### Method

`PATCH`

### Request Body

The request body for the batch endpoint contains an array of operations. Each operation is defined as follows:

#### Operation

| Property | Type | Description |
| --- | --- | --- |
| `id` | integer | Unique identifier for the operation |
| `action` | string | Action to be taken on the resource |
| `resource` | string | Resource to be updated/created/deleted |
| `data` | JSON | Data to be sent as part of the action |

#### Example Operation

[
  {
    "id": 1,
    "action": "update",
    "resource": "/v1/users/1",
    "data": {"name": "John Doe", "email": "john.doe@example.com"}
  },
  {
    "id": 2,
    "action": "delete",
    "resource": "/v1/users/2",
    "data": {}
  }
]

### Response

The response from the batch endpoint will contain an array of status codes, corresponding to the operations in the request.

#### Example Response

[
  {
    "id": 1,
    "status_code": 200
  },
  {
    "id": 2,
    "status_code": 200
  }
]

### Partial Failure Semantics

If one operation in the batch fails, the entire batch will return a failure status code.

### Atomicity Guarantees

If one operation in the batch fails, all operations before it in the batch will be reverted.

### Max Items per Batch

The maximum number of items that can be contained in a batch is 100. If the batch exceeds this size, it will return a 400 status code.
