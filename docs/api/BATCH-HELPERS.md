# BATCH-HELPERS

## Client Batch Wrapper
### Partial Failure Surfacing

The client batch wrapper is used to handle batch operations on the API. It surfaces partial failures, which means it will return a batch with some failed items and some successful items.

### Idempotency-Key Generation

The idempotency-key is a unique identifier for a batch operation. It is used to prevent duplicate operations on the API. The key is generated based on the batch payload and is returned with the response.

## Examples

### Successful Batch Operation

```http
POST /api/batch HTTP/1.1
Content-Type: application/json

{
    "operations": [
        {
            "method": "GET",
            "path": "/users/1"
        },
        {
            "method": "POST",
            "path": "/users/2"
        }
    ],
    "idempotency_key": "1234567890"
}

### Partially Failed Batch Operation

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
    "operations": [
        {
            "method": "GET",
            "path": "/users/1",
            "error": {
                "code": 404,
                "message": "User not found"
            }
        },
        {
            "method": "POST",
            "path": "/users/2",
            "result": {
                "id": 2
            }
        }
    ],
    "idempotency_key": "1234567890"
}

### Idempotency-Key Generation

The idempotency-key is generated based on the batch payload. It is used to prevent duplicate operations on the API.

```java
import java.util.UUID

public class IdempotencyKeyGenerator {
    public static String generateIdempotencyKey(Object payload) {
        return UUID.randomUUID().toString();
    }
}

### Using the Client Batch Wrapper

The client batch wrapper is used to handle batch operations on the API. It surfaces partial failures, which means it will return a batch with some failed items and some successful items.

```java
import com.example.client.BatchClient;
import com.example.model.Batch;

BatchClient client = new BatchClient("https://api.example.com");
Batch batch = new Batch();
batch.addOperation( "GET", "/users/1");
batch.addOperation("POST", "/users/2");

Response response = client.sendBatch(batch);

This will return a batch with the results of the two operations. If one of the operations fails, the response will include the error for that operation and the successful operation will be included as well.
