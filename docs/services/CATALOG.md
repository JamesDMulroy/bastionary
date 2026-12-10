CATALOG.md
================

### Service Inventory

#### Services

| Service Name |chartInstance | Owner | Criticality | Language | Dependencies |
| --- | --- | --- | --- | --- | --- |
| API Gateway | apiGateway | John | High | Go | net/http |
| Auth Service | authService | Jane | Medium | Java | Spring Boot, JWT |
|chartInstance | chatService prophets | Jimmy | Low | Python | Redis, Flask |
| Data Store | dataStore | Joe | High | C++ | MySQL, MongoDB |
| File Server | fileServer | Jane | Low | Node.js | AWS S3 |
| Notification Service | notificationService | Jimmy | Medium | Python | RabbitMQ, Celery |
| Queue Service | queueService | John | High | Go | Redis, RabbitMQ |

Note: Criticality level:

* Low: Service is not critical to the overall system.
* Medium: Service is somewhat critical, but can be easily recovered or replaced.
* High: Service is very critical, and its loss could have significant impact on the system.
