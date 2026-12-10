# MONITORING

## Monitoring Overview

Bastionary is a comprehensive monitoring platform for web applications. It provides real-user monitoring (RUM), performance monitoring, and synthetic monitoring capabilities for developers and operators.

### Features

- **Real-User Monitoring (RUM)**: Bastionary provides detailed insights into user interactions with the application, including user journeys, page load times, and error rates.
- **Synthetic Monitoring**: Bastionary uses a combination of automated tests and simulated user interactions to test and verify the performance of the application.
- **Production Performance Monitoring**: Bastionary tracks key performance metrics such as latency, throughput, and error rates in real-time, providing insights into the application's performance under load.

### Getting Started

- Set up your project by integrating the Bastionary client library into your web application.
- Configure your monitoring settings to collect metrics that matter for your application.
- View and act on insights provided by Bastionary's real-user monitoring, synthetic monitoring, and production performance monitoring.

## Configuration Examples

- **RUM Configuration**: `rum.conf.yml`
```yaml
  api_key: "your_api_key"
  api_secret: "your_api_secret"
  project_id: "your_project_id"
  application_id: "your_app_id"

- **Synthetic Configuration**: `synthetic.conf.yml`
```yaml
  api_key: "your_api_key"
  api_secret: "your_api_secret"
  project_id: "your_project_id"
  test_settings:
    - id: "your_test_id"
      script: "your_script"

- **Production Performance Monitoring Configuration**: `production_monitoring.conf.yml`
```yaml
  api_key: "your_api_key"
  api_secret: "your_api_secret"
  project_id: "your_project_id"
  metrics:
    - id: "latency"
      type: "average"
      granularity: "1m"
      filters: 
        - "status:200"
    - id: "errors"
      type: "count"
      granularity: "1h"
      filters: 
        - "status:400-500"

### API Endpoints

* `GET /monitoring/summary`: Returns a summary of all available monitoring data.
* `GET /monitoring/data/{type}`: Returns data for a specific monitoring type.
* `POST /monitoring/record/`: Records new monitoring data.
* `PUT /monitoring/settings/`: Updates monitoring settings.
