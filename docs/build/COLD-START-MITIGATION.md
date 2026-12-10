# COLD-START-MITIGATION

## Pre-warming Strategies

### Overview

The following are some strategies for pre-warming the app Bastionary, which is designed to handle cold-start situations where the app needs to quickly get up and running.

### Scheduled-Keepalive

This strategy schedules a task to periodically wake up the app from its cold state and perform some pre-warming actions. This can be useful when the app is designed to be always-on but not always actively engaged.

### Lambda-Snapstart

This strategy uses AWS Lambda to trigger a pre-warming action, such as starting a warm-up process or loading required resources. This can be useful when the app needs to quickly get up and running in response to a specific event, such as a new user sign-in.

### Cost Trade-off

Pre-warming the app can come at a cost, including:

*   Resource usage: Pre-warming may consume additional resources, such as CPU, memory, or network bandwidth.
*   Battery life: Pre-warming can decrease battery life on mobile devices.
*   User experience: Pre-warming may result in a slower, more complex user experience.
