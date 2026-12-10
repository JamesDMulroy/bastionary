**Status: Proposed**
Bastionary: Zero-downtime upgrades -- no rolling deployment support is in the design phase.

**Context**
The current Bastionary deployment process has a significant impact on the performance and availability of our services. During a deployment, the service is taken offline, and users are affected. To mitigate this, we aim to implement zero-downtime upgrades, which will allow for seamless upgrades without interrupting user activity.

**Decision**
We will implement zero-downtime upgrades using a combination of the following techniques:
* Canary rollouts
* Blue-green deployments
* Rolling updates
The goal is to minimize the impact on users and ensure that the upgrade process does not affect the overall performance and availability of our services.

**Consequences**
The implementation of zero-downtime upgrades will have the following consequences:
* Reduced downtime
* Improved user experience
* Increased deployment frequency
* Better testing and validation of new features
* Potential increase in deployment complexity and risk of bugs

**Alternatives**
We considered the following alternatives:
* Rolling back to the previous version after the upgrade
* Implementing a scheduled maintenance window
* Using a third-party service to manage rollouts
However, these alternatives were deemed not feasible due to their limitations and potential impact on user experience.
