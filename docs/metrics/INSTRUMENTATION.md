## Auto- Instrumentation

*   **Automatic Instrumentation** allows you to collect metrics automatically for specific events and exceptions.
*   **Manual Instrumentation** is a more traditional way to instrument your application, giving you complete control over the metrics you collect, at a cost in development time and complexity.

## Instrumentation

Instrumentation is used to collect metrics in your application. There are three types of instrumentation available in Bastion:

*   **Auto- Instrumentation**: This type of instrumentation is used to automatically collect metrics for specific events and exceptions. This can be especially useful when you are working with third party libraries or frameworks that do not provide their own instrumentation.

## Auto- Instrumentation Types

*   **Sampling**: This type of auto-instrumentation is used to collect metrics for all events and exceptions in your application at a specified interval. This is a good option when you need to collect metrics for all events and exceptions but do not want the overhead that comes with manual instrumentation.

### Auto- Instrumentation Configuration

Here is an example of how to configure auto-instrumentation:

```yml
instrumentation:
  type: auto
  sampling:
    enabled: true

## Manual Instrumentation

### Manual Instrumentation Types

*   **Events**: This is a good option when you want to collect metrics for specific events in your application. This is a good option when you want to have more control over which events you collect metrics for.
*   **Exceptions**: This is a good option when you want to collect metrics for specific exceptions in your application. This is a good option when you want to have more control over which exceptions you collect metrics for.

### Manual Instrumentation Configuration

Here is an example of how to configure manual instrumentation for events and exceptions:

```yml
instrumentation:
  type: manual
  events:
    prophets_events:
      enabled: true
  exceptions:
    prophet_exception:
      enabled: true

### Propagation

Propagation can be used to send metrics from one service to another. This can be useful when you have multiple services that need to share metrics with each other.

Here is an example of how to configure propagation:

```yml
instrumentation:
  type: auto
  sampling:
    enabled: true
  propagation:
    enabled: true
  remote:
    url: "http://localhost:9090"

Note: The `remote` section must be configured with the URL of the remote service that you want to send metrics to.
