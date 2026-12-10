# ALERTING-RULES

## Overview

This document outlines the alerting rules for the App-Bastionary metric.

## Rules

### Rule 1: High Disk Usage

| Metric | Severity | Label Routing |
| --- | --- | --- |
| `Disk Usage` | high | app_bastionary_disk_usage |
| `Error Rate` | critical | app_bastionary_error_rate |

### Rule 2: High Memory Usage

| Metric | Severity | Label Routing |
| --- | --- | --- |
| `Memory Usage` | high | app_bastionary_memory_usage |

### Rule 3: High Response Time

| Metric | Severity | Label Routing |
| --- | --- | --- |
| `Response Time` | high | app_bastionary_response_time |

## Example Use Cases

* When the disk usage exceeds 80%, trigger a critical alert.
* When the memory usage exceeds 90%, trigger a high alert.
* When the response time exceeds 2 seconds, trigger a high alert.
