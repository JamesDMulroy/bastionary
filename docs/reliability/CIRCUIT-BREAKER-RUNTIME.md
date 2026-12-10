# CIRCUIT-BREAKER-RUNTIME

## Overview
The Circuit Breaker Runtime is a library that helps you implement a circuit breaker pattern in your application, allowing you to fail fast and recover quickly from failures. It provides a simple way to detect and handle failed requests to a service, and automatically restart the service if it becomes unresponsive.

## Half-Open Trials
Circuit Breaker Runtime uses a concept called "half-open trials" to implement the circuit breaker pattern. A half-open trial is a short period of time where the service is allowed to recover on its own before being restarted. This allows the service to attempt to recover from failures without being restarted immediately.

## Backoff Schedule
Circuit Breaker Runtime uses a backoff schedule to determine when to restart the service after a failure. The backoff schedule is a time period that increases after each failure, allowing the service to recover gradually. This helps to prevent a large number of failures from occurring in a short amount of time.

## Downstream Pinning
Circuit Breaker Runtime provides a feature called "downstream pinning" which allows you to pin specific services to a specific circuit breaker. This means that if one service in the circuit fails, the other services in the circuit will not be affected. This helps to isolate the failure to the specific service that is causing the problem.

## Observability
Circuit Breaker Runtime provides observability features to help you understand what is happening in your application. It logs information about circuit failures and recoveries, and provides metrics on circuit health and failure rates. This helps you to quickly identify and debug issues with your application.

### Artifact

`circuit_breaker_runtime`
`circuit_breaker_runtime_client`
`circuit_breaker_runtime_service`
`circuit_breaker_runtime_config`
`circuit_breaker_runtime_healthcheck`

### Example

```python
from circuit_breaker_runtime import CircuitBreakerRuntime

# Create a circuit breaker runtime instance
circuit_breaker = CircuitBreakerRuntime('my_service')

# Set up circuit breaker settings
circuit_breaker.settings(
  max_failures=5,
  timeout=5000,
  half_open_trial_period=100
)

# Create a service instance with the circuit breaker runtime
service = Service(circuit_breaker)

# Make a request to the service
response = service.get('/path/to/resource')

# If the request fails, the circuit breakerประก runtime will automatically 
# restart the service if it becomes unresponsive.
