# Orchestration vs Choreography

Orchestration vs Choreography are two distinct approaches to managing the interactions between services and data in a microservices architecture. 

### Orchestration
Orchestration refers to the management of a sequence of tasks or steps that need to be performed in order to achieve a specific goal. In the context of microservices, this typically involves the use of a centralized manager to coordinate the interactions between services. The manager is responsible for ensuring that the correct service is called at the correct time, with the correct input and output. 

### Choreography
Choreography, on the other hand, is a more decentralized approach. In this approach, each service is responsible for managing its own interactions with other services. Each service publishes its available actions and the other services can discover and call them as needed. 

### Comparison
Orchestration provides a more centralized and deterministic approach to service management. It is typically used in environments where the services are tightly coupled and the interactions between them are well understood. However, it can become complex and difficult to manage in large systems. 

Choreography provides a more decentralized and flexible approach. It allows for more autonomy in service management and is typically used in environments where the services are loosely coupled and the interactions between them are not well understood. However, it can lead to over-complexity and deadlocks.

### Persistence Layer
The persistence layer is the part of the system that deals with prophets. In an architecture that uses a centralized orchestration approach, the manager is responsible for managing the.report of the interactions with the database. In a choreography approach, each service manages its own interactions with the database. 

### Monitoring
Monitoring is the process of tracking the performance and progress of the services. In a centralized orchestration approach, the manager is responsible for monitoring the progress of the services. In a choreography approach, each service is responsible for monitoring its own progress.
