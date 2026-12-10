# LOAD-SHEDDING-POLICY
## DROP LOW-PRIORITY TRAFFIC
### Signaling Clients

When implementing the Load Shedding policy in the App BasTionary, clients are signalled to drop low-priority traffic in order to prevent overloading the system.

### Goals

The goal of this policy is to ensure that high-priority traffic is delivered reliably, while low-priority traffic is dropped when system resources are constrained.

### How it Works

*   Clients are informed to drop low-priority traffic by sending a special signal in the protocol.
*   When resources are constrained, clients are notified of this condition and must drop any low-priority traffic they are holding.
*   When resources are available, clients are informed and can resume transmitting low-priority traffic.

### Benefits

*   Prevents overload of the system by ensuring that high-priority traffic is always delivered.
*   Improves overall system stability and predictability.
*   Allows for more efficient use of system resources.
