# COLD-STARTS.md

## Measurement
### Latency

*   **Initial Latency**: 100 ms
*   **95th Percentile**: 500 ms
*   **99th Percentile**: 1000 ms

### Latency Budget
*   **Maximum Allowed**: 500 ms
*   **Target**: 100 ms

## Mitigation
### Warm-up
*   **Warm-up Period**: 1 minute
*   **Warm-up Steps**: 100

### Provisioned Concurrency
*   **Concurrent Executions**: 10
*   **Provisioned Instances**: 5
