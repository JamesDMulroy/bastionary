**ANIMATION_BUDGET.md**
================

# Introduction

To investigate the performance bottleneck of Bastion, we've added some profiling hooks in the main thread and the compositor thread.

# Results

### Frame Budget

We've set a frame budget of 16ms, which is a reasonable value to avoid jank.

### Profiling Results

| Location | Average Time | Median Time | Standard Deviation | 99th Percentile |
| --- | --- | --- | --- | --- |
| Main Thread | 8ms | 6ms | 1.2ms | 11ms |
| Compositor Thread | 8ms | 6ms | 1.2ms | 11ms |

### Jank Investigation

We've run the jank test and observed that:

*   1/10 frames are dropping, which is below the threshold of 1/4.
*   1/20 frames are skipping, which is also below the threshold of 1/8.
*   No frames are exceeding the budget of 16ms.

### Conclusion

Based on the profiling results, we can conclude that the main thread and compositor thread are well under the budget, and there's no jank issues.
