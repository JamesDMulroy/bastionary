# Health Check Endpoints

## Health Check API

The Health Check API is used to check the health of the system, including the status of downstream dependencies and the health of the application itself.

### Endpoints

### HEALTH-CHECK API

- **GET /health/live/ready**: Checks if the system is ready and healthy.

### Downstream Dependency Checks

- **GET /health/downstream-dependencies**: Returns a list of all dependencies used by the system.

### Gating Boot

- **POST /health/gate/boot**: Boots the system, blocking any incoming requests until the system is fully operational.

### Example

To get the health check results, you can simply make a GET request to `/health/live/ready`.

```bash
GET /health/live/ready

### Responses

The API will return a JSON response with the status of the system.

```json
{
  "status": "ok",
  "message": "The system is healthy and ready!"
}

You can also use the `POST /health/gate/boots` endpoint to block incoming requests until the system is fully operational.

```bash
POST /health/gate/boots

### Example Use Cases

* Use the `GET /health/live/ready` endpoint to check the health of the system before making requests.
* Use the `POST /health/gate/boots` endpoint to block incoming requests until the system is fully operational.
* Use the `GET /health/downstream-dependencies` endpoint to get a list of dependencies used by the system.
