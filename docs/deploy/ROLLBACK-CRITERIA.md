# Auto-Deploy Rollback Criteria

## Overview

When a deploy fails, our system will automatically trigger a rollback. However, there are situations where a manual override is necessary. This document outlines the criteria and procedures for both automatic and manual rollbacks.

### Automatic Rollback

The system will automatically trigger a rollback under the following conditions:

1. **Deploy Failure**: If a deploy fails due to a critical error, the system will automatically trigger a rollback.
2. **API Error**: If an API call fails, the system will automatically trigger a rollback.
3. **Dependency Error**: If a dependency check fails, the system will automatically trigger a rollback.

### Manual Override

In situations where an automatic rollback is not possible or necessary, a manual override can be triggered by the deployment team. This can be done through a custom script or a manual intervention in the deploy process.

### Communication

Before triggering a rollback, the following comms will be performed:

1. **Notification to deploy team**: The deploy team will be notified via Slack or email of the failed deploy and the reason for the rollback.
2. **Notification to affected stakeholders**: The affected stakeholders will be notified of the rollback and the reason for the rollback.
3. **Update to deploy logs**: The deploy logs will be updated with the reason for the rollback.

### Manual Rollback Procedure

1. **Identify the cause of failure**: Determine the root cause of the deploy failure.
2. **Trigger the rollback**: Trigger the manual rollback process.
3. **Verify the rollback**: Verify that the rollback was successful and that the application is now in a stable state.
4. **Notify affected stakeholders**: Notify the affected stakeholders that the rollback was successful.
5. **Update deploy logs**: Update the deploy logs with the reason for the rollback and the resolution.
