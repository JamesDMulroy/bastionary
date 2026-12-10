Here is the requested artifact in Markdown format:

# Instrumentation
The instrumentation system in Bastionary is used for tracking and logging events related to the application. It helps developers to monitor and debug the system more effectively. 

## Types of Events
Bastionary uses the following types of events:

### Logging Events
Logging events are used for tracking important events, such as errors, warnings, and information messages. These events are typically used for debugging and troubleshooting purposes.

### Decision Events
Decision events are used for tracking decisions made by the application, such as API calls, user interactions, and other important decisions. These events help to understand the flow of the application and identify potential bottlenecks.

### Exposure Events
Exposure events are used for tracking exposure events, such as API calls, user interactions, and other external interactions with the application. These events help to understand how the application is being used and identify potential security vulnerabilities.

## Types of Log Levels
Bastionary uses the following types of log levels:

### Debug
Debug log level is used for tracking debugging events, such as errors and warnings.

### Info
Info log level is used for tracking information messages.

### Warning
Warning log level is used for tracking warnings.

### Error
Error log level is used for tracking errors.

### Critical
Critical log level is used for tracking critical errors minimalist messages.

## How to Use Instrumentation
To use the instrumentation system in Bastionary, you need to:

### Enable Instrumentation
To enable instrumentation, you need to set the `INSTRUMENTATION_ENABLED` environment variable to `true` in your `bastionary.yml` file.

### Capture Events
To capture events, you need to use the `@event` decorator in your JavaScript code. For example:
```javascript
import { event } from 'bastionary';

event('my_event', 'info', 'This is an info message');
### Log Events
To log events, you can use the `logger` function in your JavaScript code. For example:
```javascript
import { logger } from 'bastionary';

logger('my_event', 'info', 'This is an info message');
### Analyze Events
To analyze events, you can use the `analyser` function in your JavaScript code. For example:
```javascript
import { analyser } from 'bastionary';

analyser('my_event').then((result) => console.log(result));
