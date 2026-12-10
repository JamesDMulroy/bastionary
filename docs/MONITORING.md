# Monitoring

## Health Checks

* **Service Discovery**: We use the following health checks to determine the status of the app:
  * HTTP status code: Check if the service responds with HTTP status code 200-299
  * Response time: Check if the response time is within the specified time limit (e.g., 200ms, 500ms)
  * Error count: Check if the error count is within the specified threshold (e.g., 1 error in 10 requests)

## SLO/SLA

* **Service Level Objective (SLO)**:
  * Uptime: 99.99%
  * Error rate: 1%
  * Response time: 200ms

## Alert Channels

* **Notification channels**:
  * Slack: #bastionary-slack
  * PagerDuty: #bastionary-pagerduty
  * Email: bastionary-alerts@your-email.com
  * Phone: Your phone number

## Dashboard Locations

* **Dashboards**:
  * Grafana: http://grafana.your-domain.com
  * Prometheus: http://your-prometheus-instance.your-domain.com
  * Node Exporter: http://your-node-exporter-instance.your-domain.com

## Paging Rules

* **Paging rules**:
  * Critical: If 4 errors in a row, page the team
  * Warning: If 2 errors in a row, page the on-call engineer
  * Error rate threshold: If 1% of requests fail, page the on-call engineer
