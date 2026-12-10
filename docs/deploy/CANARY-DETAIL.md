# CANARY-DETAIL.md

## Overview

CANARY provides a simple yet powerful way to implement service-mesh with weighted routing, automated promotion criteria, and error-rate guard.

## Features

### Weighted Routing

* Allows for weighted routing of requests between microservices, enabling efficient distribution of traffic and promoting high availability.
* Supports multiple weighted routing rules, allowing for fine-grained control over traffic distribution.

### Automated Promotion Criteria

* Enables automated promotion or demotion of microservices based on predefined criteria, such as request rate, error rate, or latency.
* Supports multiple promotion criteria, allowing for flexible and dynamic decision-making.

### Error-Rate Guard

* Provides real-time monitoring and alerting for error rates across microservices, enabling rapid identification and mitigation of issues.
* Supports customizable alerting and notification mechanisms.

## Architecture

CANARY consists of the following components:

* **Canary Agent**: Responsible for monitoring and routing requests to microservices.
* **Promotion Controller**: Manages promotion rules and decisions.
* **Error-Rate Monitor**: Monitors error rates and alerts on anomalies.
* **Configuration Store**: Stores and updates configuration settings for CANARY.

## Configuration

CANARY can be configured using a YAML file, which defines the following settings:

* **Weighted Routing Rules**: Specifies weighted rules for request distribution.
* **Promotion Criteria**: Defines criteria for automated promotion or demotion of microservices.
* **Error-Rate Thresholds**: Sets alerting thresholds for error rates.
* **Alerting Mechanisms**: Configures alerting mechanisms for error rate anomalies.

## Examples

### Weighted Routing Rules

```yaml
weightedRoutingRules:
  rule1:
    service: service1
    weight: 0.5
  rule2:
    service: service2
    weight: 0.3

### Promotion Criteria

```yaml
promotionCriteria:
  requestRateThreshold: 100
  errorRateThreshold: 0.1
  promotionRules:
    rule1:
      service: service1
      action: promote
    rule2:
      service: service2
      action: demote

### Error-Rate Thresholds

```yaml
errorRateThresholds:
  high: 10
  critical: 50

## API

CANARY provides a RESTful API for managing configuration and monitoring error rates. API endpoints include:

* `/config`: Returns current configuration settings.
* `/metrics`: Returns error rate metrics for all microservices.
* `/promotion`: Promotes or demotes a microservice based on defined criteria.
* `/alert`: Sends alerting messages for error rate anomalies.
