# Capacity Planning

## Overview

The Capacity Planning module is designed to manage and optimize the capacity of the Bastionary system.

### Assumptions

*   The system has a fixed total capacity of 100 units.
*   The current capacity is 80 units.
*   The growth rate is 10% per quarter.
*   The scaling triggers are:
    *   Reach 90% capacity: 2-week notice for scaling up.
    *   Reach 100% capacity: 4-week notice for scaling up.
    *   Reach 50% capacity: 2-week notice for scaling down.
*   Headroom: 20% buffer for scaling decisions.
*   Hot path bottlenecks:
    *   CPU utilization: 80% threshold.
    *   Memory utilization: 70% threshold.

### Scale Up/Down Decisions

The system will scale up when:
*   The current capacity is 90% or higher, and at least 2 weeks' notice is provided.

The system will scale down when:
*   The current capacity is 50% or lower, and at least 2 weeks' notice is provided.

### Scaling Schedule

| Trigger | Threshold | Notice Period |
| --- | --- | --- |
| Scale Up | 90% | 2 weeks |
| Scale Up | 100% | 4 weeks |
| Scale Down | 50% | 2 weeks |
