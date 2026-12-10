# SENTRY CONFIG

The configuration for the SENTRY project.

## DSN (Distributed System Noise) setup

* The DSN system is used to collect and store errors and performance data.
* The following configurations can be modified in this file:
  * `dsn_enabled`: Enables or disables DSN entirely.
  * `dsn_tags`: A list of tags that should be applied to all errors.
  * `release`: The release version of the project.

### Source Maps

The source maps are used to map between error types and the corresponding SENTRY tags.

```json
{
  "error-type-sources": {
    "error-type": {
      "source": ["path/to/source/file"]
    }
  }
}

### Release Tagging

The release tagging system is used to identify which versions of the release are currently being tracked.

```toml
[[source]]
version = "1.0.0"
tag = "1.0.0"

### Sampling

The sampling system is used to randomly select which error events are sent to SENTRY.

```json
{
  "sampling": {
    "rate": 0.5
  }
}

### Ignore Errors

The ignore errors list is used to specify which errors should be ignored by the DSN system.

```json
["error-type1", "error-type2"]

### Performance Monitoring

The performance monitoring system is used to track performance metrics.

```json
{
  "performance": {
    "metrics": [
      "cpu_usage",
      "memory_usage"
    ]
  }
}

### Example

Here is an example of a basic configuration:

```toml
# DSN Setup

dsn_enabled = true

# Source Maps

{
  "error-type-sources": {
    "error-type": {
      "source": ["path/to/source/file"]
    }
  }
}

# Release Tagging

[[source]]
version = "1.0.0"
tag = "1.0.0"

# Sampling

{
  "sampling": {
    "rate": 0.5
  }
}

# Ignore Errors

["error-type1", "error-type2"]

# Performance Monitoring

{
  "performance": {
    "metrics": [
      "cpu_usage",
      "memory_usage"
    ]
  }
}

Remember to replace the above examples with your own configuration settings.
