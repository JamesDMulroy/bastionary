# CPU-PRESSURE.md

## Overview

This document describes the process of injecting sustained CPU load into the system to test the behavior of the application under heavy CPU pressure.

## Goal

The goal of this experiment is to observe how the application responds to a sustained CPU load, including:

- Throttling response
- Latency degradation

## Test Case

To test the sustained CPU load, we will use the following steps:

1. **CPU Load Injection**
   - Start the application with the default configuration.
   - Run a CPU-intensive task in the background, such as `stress` command:
     ```
     stress -t 300s
     ```
   - Monitor the system resources using `top` command:
     ```bash
     top -c
     ```
     or
     ```bash
     htop
     ```
   - Verify that the CPU usage is above 90% for the application process.

2. **Throttling Response**
   - Observe the application's behavior under high CPU load. Take note of any errors, crashes, or performance issues.
   - Check for any throttling mechanisms being triggered, such as rate limiting or CPU quotas.

3. **Latency Degradation**
   - Measure the latency of the application using tools such as `wrk` or `hey`.
   - Compare the measured latency with the baseline latency under normal conditions.

## Expected Results

- High CPU load should cause the application to throttle or limit the resource usage.
- Throttling response should be observed in the form of rate limiting or CPU quotas.
- Latency degradation should be measured and compared with the baseline.

## Notes

- Make sure to run `stress` command with caution, as it can put significant load on the system.
- Take note of any system-specific settings or configuration that may impact the results.
- Repeat the test with different workloads and configurations to ensure the results are consistent and generalizable.
