# BURST-HANDLING

The following parameters govern the behavior of the burst capacity, refill rate, and hot-tenant detection for an app instance of Bastion.

### Burst Capacity

*   **Burst Threshold**: 0.5
*   **Burst Rate**: 100
*   **Burst Window**: 1m (1 minute)
*   **Burst Period**: 5m (5 minutes)

### Refill Rate

*   **Initial Refill Rate**: 5
*   **Maximum Refill Rate**: 100
*   **Refill Interval**: 1m (1 minute)

### Hot-Tenant Detection

*   **Initial Hot-Tenant Threshold**: 100
*   **Maximum Hot-Tenant Threshold**: 500
*   **Hot-Tenant Interval**: 1m (1 minute)
*   **Hot-Tenant Duration**: 5m (5 minutes)

### Configuration File Format

The configuration file format for BURST-HANDLING is YAML.
