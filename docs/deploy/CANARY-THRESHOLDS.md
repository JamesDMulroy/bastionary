# Canary Thresholds
### Overview
This document outlines the thresholds for canary advancement in terms of error-rate, p99, and pump-status.

### Error Rate Thresholds
The error rate threshold is the maximum allowed percentage of requests that can fail before a canary is considered to have failed.

* 5%: Critical threshold, above which the canary will be marked as failed and will not be promoted.
* 1%: Warning threshold, above which the canary will be marked as caution and will be closely monitored.

### P99 Thresholds
The p99 threshold is the maximum amount of time a canary can take to complete a task before it is considered slow.

* 500ms: Critical threshold, above which the canary will be marked as failed and will not be promoted.
* 1000ms: Warning threshold, above which the canary will be marked as caution and will be closely monitored.

### Pump Status Thresholds
The pump status thresholds are used to determine when to advance to the next canary version.

* Critical: 0.9: Above this threshold, the pump will be considered to be stuck and will automatically advance to the next canary version.
* Warning: 0.8: Above this threshold, the pump will be marked as caution and will automatically advance to the next canary version if it is below the critical threshold.
