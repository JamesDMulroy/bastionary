**Circuit Breaker**
================

**Introduction**
---------------

The circuit breaker is a feature that helps us detect when the system is overwhelmed and prevent further failures by triggering a failover or fallback to a backup system. Here is the list of documents that describe the implementation of the circuit breaker:

### Half Open / Closed States

*   Half Open: In this state, the circuit breaker is open but still allows some traffic to pass through.
*   Closed: In this state, the circuit breaker is fully closed and blocks all traffic.

### Failure Threshold

*   The failure threshold is the number of failures that can occur before the circuit breaker trips and triggers a failover.
*   The default failure threshold is 3 but can be adjusted.

### Sliding Window

*   The sliding window is the time window in which the failures are counted towards the failure threshold.
*   The default sliding window is 5 seconds but can be adjusted.

### Downstream Protection

*   Downstream protection is a feature that prevents the circuit breaker from triggering a failover if the system is already in a failover state.
*   Downstream protection is enabled by default but can be disabled.

### Examples

*   `circuit_breaker.open()` : Open the circuit breaker
*   `circuit_breaker.close()` : Close the circuit breaker
*   `circuit_breaker.set_failure_threshold(5)` : Set the failure threshold to 5
*   `circuit_breaker.set_sliding_window(10)` : Set the sliding window to 10 seconds
*   `circuit_breaker.report_failure()` : Report a failure to the circuit breaker

### Usage

// open the circuit breaker
circuit_breaker.open()

// close the circuit breaker
circuit_breaker.close()

// set the failure threshold to 5
circuit_breaker.set_failure_threshold(5)

// set the sliding window to 10 seconds
circuit_breaker.set_sliding_window(10)

// report a failure to the circuit breaker
circuit_breaker.report_failure()
