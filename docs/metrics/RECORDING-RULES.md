# RECORDING-RULES

### Prometheus recording rules

Prometheus recording rules are defined in the `prometheus.yml` file. These rules are used to automatically generate metrics for a service.

### Rule format

Each rule is defined as follows:

```yaml
groups:
  - name: <rule_name>
    rules:
      <rule_name>:
        expr: <metric_expr>
        labels:
          <label_name>: <label_value>
        interval: <interval>

*   `name`: The name of the rule.
*   `rules`: A list of rules.
*   `expr`: The expression to evaluate to generate the metric.
*   `labels`: A list of labels to attach to the generated metric.
*   `interval`: The interval at which the rule is evaluated.

### Example

```yaml
groups:
  - name: memory_usage
    rules:
      memory_usage:
        expr: (node_memory_total - (node_memory_free + node_memory_buffers + node_memory_cached + node_memory_directly_committed)) / node_memory_total
        labels:
          resource: node
        interval: 1m

### Available labels

| Label | Description |
| --- | --- |
| resource | The name of the resource. |
| instance | The name of the instance. |

### Available metrics

The following metrics are available:

| Metric | Description |
| --- | --- |
| memory_usage | The ratio of used memory to total memory. |
| cpu_usage | The ratio of used CPU to total CPU. |

### Available intervals

| Interval | Description |
| --- | --- |
| 1m | 1 minute. |
| 5m | 5 minutes. |
| 10m | 10 minutes. |
| 1h | 1 hour. |
| 1d | 1 day. |
| 1w | 1 week. |
| 1mon | 1 month. |
| 1year | 1 year. |

Note that the `interval` can be modified in the `prometheus.yml` file.
