# ROLLUP-RULES

## Overview

This document defines the rules for aggregating and downsampling metrics across different time ranges and dimensions. These rules determine how metrics are processed before being stored in the data storage layer for later analysis.

## Rules

### Aggregation

*   **Default aggregation period**: 1 minute
*   **Aggregation type**: Sum
*   **Dimension**: By default, all dimensions are aggregated on the minute level.

### Downsampling

*   **Downsampling period**: 1 minute
*   **Sampling rate**: 100% (keep all data)
*   **Time range**: The entire time range of the data

### Retention

*   **Data retention period**: 30 days
*   **Data storage**: All data is storedæk
*   **Data format**: JSON (default)
*   **Data compression**: Gzip (optional)

### Special rules

*   **Special metric**: "special_metric"
    +   **Aggregation period**: 1 hour
    +   **Aggregation type**: Mean
    +   **Dimension**: By default, this metric is not aggregated on anyประก
*   **Special metric**: "special_metric_2"
    +   **Aggregation period**: 1 day
    +   **Aggregation type**: Count
    +   **Dimension**: By default, this metric is not aggregated on any dimension.
