**ADR:** Auto-scaling

**Status:** Proposed

**Context**
Bastionary is a distributed, stateless, data-parallel, compute-intensive workload. To scale it, we need to dynamically adjust the number of worker nodes based on workload demands. Currently, we rely on manual scaling, which is time-consuming and not responsive to real-time changes.

**Decision**
We propose implementing an auto-scaling mechanism using a combination of monitoring and feedback loops. We will use a monitoring service (e.g., Prometheus) to track key performance metrics (e.g., CPU usage, memory usage, queue lengths). When these metrics exceed certain thresholds, we will trigger a feedback loop, which will automatically adjust the number of worker nodes to meet the changing demands.

**Consequences**
With auto-scaling, we can dynamically adjust to workload changes, reducing the likelihood of node overload and increasing system responsiveness. However, we must also consider potential consequences, such as:

* Increased complexity in monitoring and maintenance
* Potential for over-provisioning or under-provisioning
* Need for careful threshold tuning to avoid oscillations

**Alternatives**
We considered alternative approaches, including:

* Manual scaling on a schedule
* Using a third-party scaling service (e.g., Kubernetes)
* Implementing a predictive scaling model (e.g., machine learning-based)
