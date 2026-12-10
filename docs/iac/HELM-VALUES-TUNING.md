# helm-values-tuning

## Values File Overview

The `values.yaml` file is a special file in the Helm chart, used to store customizable values that can be updated or overridden by end-users when installing or upgrading a chart. Here are some guidelines on how to structure your `values.yaml` file in a hierarchical manner:

### Top-level keys

The top-level keys in the `values.yaml` file are the main categories of values that can be customized. Each top-level key should correspond to a specific area or feature of your application.

### Nested keys

Under each top-level key, you can have nested keys that further categorize and group related values. These nested keys are also customizable.

### Values

The actual values themselves should be simple and concise. For example:

```yaml
# Top-level key: database
# Nested key: host
host: example.com

# Top-level key: database
# Nested key: port
port: 5432

# Top-level key: api
# Nested key: endpoint
endpoint: /example

# Top-level key: security
# Nested key: tls
tls: true

### Environment-specific values

You can also define environment-specific values by using the `.Values` object. For example:

```yaml
# Top-level key: database
# Nested key: host
# Environment-specific values
Values:
  production:
    host: production.example.com

  development:
    host: dev.example.com

By structuring your values in this way, you can:

*   Define simple and consistent naming conventions for values
*   Improve code readability and maintainability
*   Make it easier for end-users to understand and customize values when upgrading or installing the chart
*   Support multiple environments with minimal changes

### Example Use Cases

Here are some examples of how you can use this structure:

*   Defining a database connection string for different environments
*   Customizing the API endpoint for a specific deployment
*   Enabling or disabling TLS encryption for production or development environments

Remember, the goal is to keep the values simple and organized, making it easier for end-users to customize and for developers to maintain the chart.
