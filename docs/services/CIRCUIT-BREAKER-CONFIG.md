# CIRCUIT-BREAKER-CONFIG
================================

## Introduction

This document outlines the configuration options for the Circuit Breaker, used to manage and optimize its behavior in the context of the application.

## Config Options

### Timeout

*   **timeout**: Specify the timeout duration for the Circuit Breaker. This setting determines the time after which the circuit will be closed if it experiences repeated failures.
*   **timeout-units**: Specify the units for the timeout duration (e.g., "ms", "s", "m", "h").

### Failure Threshold

*   **failure-threshold**: Specify the number of consecutive failures after which the circuit will be closed. A higher number requires more failures to trigger the circuit breaker.
*   **failure-units**: Specify the units for the failure threshold (e.g., "count").

### Half-Open Trial

*   **half-open**: Specify whether to use a half-open trial approach or not, which allows for gradual re-opening of the circuit instead of an all-or-nothing approach.
