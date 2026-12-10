**Bastionary Documentation: Observability**
=====================================

**Metrics**
-----------

Bastionary exposes metrics for monitoring and observability. The metrics are divided into four categories:

### Metric Names

*   `session_count`: The total number of sessions.
*   `error_count`: The total number of errors.
*   `latency`: The average latency.
*   `response_time`: The average response time.

### Metric Instrumentation

The metrics are collected by instrumenting key points in the application workflow:

*   **Web Service**: The metrics are collected for each incoming and outgoing web service call.
*   **Service Call**: The metrics are collected for each service call made by the application.
*   **Database Query**: The metrics are collected for each database query executed.
*   **Application Code**: The metrics are collected for critical points in the application code.

### Metric Shipment

Bastionary ships the metrics to:

*   **InfluxDB**: Metrics are shipped to InfluxDB for storage and querying.
*   **Prometheus**: Metrics are shipped to Prometheus for scraping and monitoring.

### Metric Querying

You can query the metrics using:

*   **InfluxDB Query Language (IQL)**: You can use IQL to query the metrics stored in InfluxDB.
*   **Prometheus Query Language (PromQL)**: You can use PromQL to query the metrics scraped by Prometheus.

### Metric Retention

Bastionary retains metrics for 7 days.

**Log Fields**
-------------

Bastionary exposes log fields for monitoring and debugging. The log fields are:

### Log Field Types

*   **HTTP**: Logs for HTTP requests and responses.
*   **Service**: Logs for service calls.
*   **Database**: Logs for database queries.
*   **Application**: Logs for critical points in the application code.

### Log Fields

*   **`level`**: The log level (e.g., debug, info, warn, error).
*   **`timestamp`**: The timestamp of the log entry.
*   **`message`**: The log message.
*   **`service_name`**: The name of the service that generated the log entry.
*   **`http_method`**: The HTTP method of the log entry (e.g., GET, POST, PUT, DELETE).
*   **`http_status`**: The HTTP status code of the log entry.
*   **`http_response_time`**: The time taken to process the HTTP request.
*   **`service_time`**: The time taken to process the service call.
*   **`db_query_time`**: The time taken to process the database query.
*   **`app_code_time`**: The time taken to process the application code.

### Log Shipment

Bastionary ships logs to:

*   **File**: Logs are shipped to a file for storage and debugging.
*   **Syslog**: Logs are shipped to the system log for monitoring.

### Log Querying

You can query the logs using:

*   **LogQL**: You can use LogQL to query the logs stored in the file or system log.

### Log Retention

Bastionary retains logs for 14 days.

### Tracing

Bastionary exposes tracing fields for monitoring and debugging. The tracing fields are:

### Tracing Field Types

*   **HTTP**: Tracing fields for HTTP requests and responses.
*   **Service**: Tracing fields for service calls.
*   **Database**: Tracing fields for database queries.
*   **Application**: Tracing fields for critical points in the application code.

### Tracing Fields

*   **`trace_id`**: The tracing ID of the log entry.
*   **`span_id`**: The tracing span ID of the log entry.
*   **`parent_id`**: The tracing parent ID of the log entry.
*   **`service_name`**: The name of the service that generated the tracing field.

### Tracing Shipment

Bastionary ships traces to:

*   **Jaeger**: Tracing is shipped to Jaeger for storage and monitoring.
*   **Zipkin**: Tracing is shipped to Zipkin for monitoring.

### Tracing Querying

You can query the traces using:

*   **TraceQL**: You can use TraceQL to query the traces stored in Jaeger or Zipkin.

### Tracing Retention

Bastionary retains traces for 30 days.
