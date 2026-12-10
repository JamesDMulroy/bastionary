# Featureæk via API, Header-Based Override, Gradual Rollout

## Overview

Bastionary allows you to minimalistically manage feature flags for your application using an API.

## How it works

1. Define a feature flag via the API.
2. Apply the feature flag using an API-based override.
3. Gradually rollout the featureประก

## Usage

### Define Feature Flag

```bash
PATCH /api/flags/{flagId} HTTP/1.1
Host: bastionary.example.com
Content-Type: application/json

{
  "flag": {
    "name": "my_feature_flag",
    "description": "This is a feature flag",
    "enabled": false
  }
}

### Apply Feature Flag

```bash
GET /api/override?flag=my_feature_flag HTTP/1.1
Host: bastionary.example.com

### Gradual Rollout

```bash
PATCH /api/flags/{flagId}/rollout HTTP/1.1
Host: bastionary.example.com
Content-Type: application/json

{
  "rollout": {
    "percentage": 0.5,
    "duration": 3600000  // 1 hour
  }
}

## Response Codes

* 200 OK: Feature flag defined and applied successfully.
* 400 Bad Request: Feature flag definition invalid.
* 500 Internal Server Error: Server error.

## Example Use Cases

* Gradually rollout a new feature to a percentage of users over a period of time.
* Apply feature flags for specific user groups or segments.
* Log and analyze feature flag adoption and impact.
